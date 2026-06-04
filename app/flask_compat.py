"""Compatibility layer for running FastAPI-style route modules on Flask."""
import asyncio
import inspect
import re
import types
from functools import wraps
from types import SimpleNamespace
from typing import Any, Callable, Dict, Optional

from flask import (
    Blueprint,
    Flask,
    abort,
    current_app,
    make_response,
    redirect as flask_redirect,
    render_template,
    request as flask_request,
    send_from_directory,
    jsonify,
)
from werkzeug.datastructures import FileStorage


class HTTPAuthorizationCredentials:
    def __init__(self, scheme: str, credentials: str):
        self.scheme = scheme
        self.credentials = credentials


class HTTPBearer:
    def __init__(self, auto_error: bool = True):
        self.auto_error = auto_error

    def __call__(self, request: "Request") -> Optional[HTTPAuthorizationCredentials]:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            if self.auto_error:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid authentication credentials")
            return None
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            if self.auto_error:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid authentication credentials")
            return None
        return HTTPAuthorizationCredentials(scheme=parts[0], credentials=parts[1])


class StaticFiles:
    def __init__(self, directory: str):
        self.directory = directory


FastAPI = Flask


class Depends:
    def __init__(self, dependency: Callable[..., Any]):
        self.dependency = dependency


class HTTPException(Exception):
    def __init__(self, status_code: int = 500, detail: Any = None, headers: Optional[Dict[str, str]] = None):
        self.status_code = status_code
        self.detail = detail
        self.headers = headers or {}


class status:
    HTTP_200_OK = 200
    HTTP_201_CREATED = 201
    HTTP_202_ACCEPTED = 202
    HTTP_204_NO_CONTENT = 204
    HTTP_400_BAD_REQUEST = 400
    HTTP_401_UNAUTHORIZED = 401
    HTTP_403_FORBIDDEN = 403
    HTTP_404_NOT_FOUND = 404
    HTTP_409_CONFLICT = 409
    HTTP_413_REQUEST_ENTITY_TOO_LARGE = 413
    HTTP_429_TOO_MANY_REQUESTS = 429
    HTTP_500_INTERNAL_SERVER_ERROR = 500


class Request:
    """Minimal request wrapper that mimics FastAPI/Starlette request behavior."""

    def __init__(self, flask_request):
        self._flask_request = flask_request

    @property
    def headers(self):
        return self._flask_request.headers

    @property
    def cookies(self):
        return self._flask_request.cookies

    @property
    def method(self):
        return self._flask_request.method

    @property
    def url(self):
        return self._flask_request.url

    @property
    def path(self):
        return self._flask_request.path

    @property
    def app(self):
        return current_app

    @property
    def files(self):
        return self._flask_request.files

    @property
    def form_data(self):
        return self._flask_request.form

    @property
    def args(self):
        return self._flask_request.args

    @property
    def remote_addr(self):
        return self._flask_request.remote_addr

    @property
    def client(self):
        forwarded = self._flask_request.headers.get("X-Forwarded-For", "")
        if forwarded:
            host = forwarded.split(",")[0].strip()
        else:
            host = self._flask_request.remote_addr
        return SimpleNamespace(host=host)

    async def form(self):
        return self._flask_request.form

    async def json(self):
        body = self._flask_request.get_json(silent=True)
        return body if body is not None else {}

    async def body(self):
        return self._flask_request.get_data()


class File:
    def __init__(self, default: Any = None):
        self.default = default


class Form:
    def __init__(self, default: Any = None):
        self.default = default


class UploadFile:
    """Wraps a Flask FileStorage object in an async-compatible interface."""

    def __init__(self, file_storage: FileStorage):
        self._file_storage = file_storage
        self.filename = getattr(file_storage, "filename", "")
        self.content_type = getattr(file_storage, "content_type", "")

    async def read(self) -> bytes:
        return self._file_storage.stream.read()

    async def seek(self, offset: int):
        self._file_storage.stream.seek(offset)

    async def close(self):
        try:
            self._file_storage.close()
        except Exception:
            pass


class BaseResponse:
    def __init__(self):
        self._flask_response = None

    def build_response(self):
        raise NotImplementedError

    def to_flask_response(self):
        if self._flask_response is None:
            self._flask_response = self.build_response()
        return self._flask_response

    def set_cookie(self, *args, **kwargs):
        resp = self.to_flask_response()
        resp.set_cookie(*args, **kwargs)

    def delete_cookie(self, *args, **kwargs):
        resp = self.to_flask_response()
        resp.delete_cookie(*args, **kwargs)


class Response(BaseResponse):
    def __init__(self, content: Any = "", media_type: str = "text/plain", status_code: int = 200):
        super().__init__()
        self.content = content
        self.media_type = media_type
        self.status_code = status_code

    def build_response(self):
        response = make_response(self.content, self.status_code)
        response.headers["Content-Type"] = self.media_type
        return response


class JSONResponse(Response):
    def __init__(self, content: Any, status_code: int = 200):
        super().__init__(content, media_type="application/json", status_code=status_code)

    def build_response(self):
        return make_response(jsonify(self.content), self.status_code)


class RedirectResponse(BaseResponse):
    def __init__(self, url: str, status_code: int = 302):
        super().__init__()
        self.url = url
        self.status_code = status_code

    def build_response(self):
        return flask_redirect(self.url, code=self.status_code)


class HTMLResponse(Response):
    def __init__(self, content: str = "", status_code: int = 200):
        super().__init__(content, media_type="text/html", status_code=status_code)


class APIRouter:
    _router_counter = 0

    def __init__(self, prefix: str = "", name: Optional[str] = None):
        self.prefix = prefix or ""
        if name:
            blueprint_name = name
        else:
            blueprint_name = self.prefix.strip("/").replace("/", "_")
            if not blueprint_name:
                APIRouter._router_counter += 1
                blueprint_name = f"root_{APIRouter._router_counter}"
        self.bp = Blueprint(blueprint_name, __name__, url_prefix=self.prefix)

    def _convert_path(self, path: str, func: Callable[..., Any]) -> str:
        def replace(match):
            name = match.group(1)
            annotation = None
            try:
                annotation = inspect.signature(func).parameters[name].annotation
            except Exception:
                annotation = None
            if annotation is int:
                return f"<int:{name}>"
            return f"<{name}>"

        return re.sub(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", replace, path)

    def _invoke_dependency(
        self,
        dep: Callable[..., Any],
        request_obj: Request,
        bound_args: Dict[str, Any],
    ) -> tuple[Any, list]:
        """Resolve nested Depends() parameters, then call the dependency."""
        try:
            signature = inspect.signature(dep)
        except (ValueError, TypeError):
            result = dep()
            if inspect.isawaitable(result):
                result = asyncio.run(result)
            return result, []

        dep_kwargs: Dict[str, Any] = {}
        generators: list = []
        merged_args = dict(bound_args)

        for dep_name, dep_param in signature.parameters.items():
            if dep_name in merged_args:
                dep_kwargs[dep_name] = merged_args[dep_name]
                continue
            value, gen = self._resolve_param(dep_name, dep_param, request_obj, merged_args)
            dep_kwargs[dep_name] = value
            merged_args[dep_name] = value
            if gen is not None:
                generators.append(gen)

        result = dep(**dep_kwargs)
        if inspect.isgenerator(result):
            try:
                value = next(result)
            except StopIteration:
                return None, generators
            generators.append(result)
            return value, generators
        if inspect.isawaitable(result):
            result = asyncio.run(result)
        return result, generators

    def _resolve_param(self, name: str, param: inspect.Parameter, request_obj: Request, bound_args: Dict[str, Any]):
        if name in bound_args:
            return bound_args[name], None

        if param.annotation is Request or name == "request":
            return request_obj, None

        if isinstance(param.default, Depends):
            result, generators = self._invoke_dependency(
                param.default.dependency, request_obj, bound_args
            )
            if len(generators) == 1:
                return result, generators[0]
            if generators:
                return result, generators
            return result, None

        if isinstance(param.default, File):
            storage = flask_request.files.get(name)
            return (UploadFile(storage) if storage else None), None

        if isinstance(param.default, Form):
            value = flask_request.form.get(name, param.default.default)
            if param.annotation is int and value is not None and value != "":
                try:
                    return int(value), None
                except ValueError:
                    return param.default.default, None
            return value, None

        if name in flask_request.args:
            raw = flask_request.args.get(name)
            if param.annotation is int:
                try:
                    return int(raw), None
                except (TypeError, ValueError):
                    return (param.default if param.default is not inspect._empty else None), None
            if param.annotation is float:
                try:
                    return float(raw), None
                except (TypeError, ValueError):
                    return (param.default if param.default is not inspect._empty else None), None
            return raw, None

        if param.default is not inspect._empty:
            return param.default, None

        return None, None

    def _wrap_function(self, func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def inner(**kwargs):
            request_obj = Request(flask_request)
            signature = inspect.signature(func)
            bound_args = dict(kwargs)
            dependencies_to_close = []

            for name, param in signature.parameters.items():
                if name in bound_args:
                    continue
                value, dependency_generator = self._resolve_param(name, param, request_obj, bound_args)
                bound_args[name] = value
                if dependency_generator is not None:
                    if isinstance(dependency_generator, list):
                        dependencies_to_close.extend(dependency_generator)
                    else:
                        dependencies_to_close.append(dependency_generator)

            try:
                result = func(**bound_args)
                if inspect.isawaitable(result):
                    result = asyncio.run(result)
            except HTTPException as exc:
                return http_exception_to_response(exc)

            finally:
                for dep in dependencies_to_close:
                    try:
                        next(dep)
                    except StopIteration:
                        pass
                    finally:
                        dep.close()

            if isinstance(result, BaseResponse):
                return result.to_flask_response()
            if isinstance(result, dict):
                return jsonify(result)
            return result

        return inner

    def route(self, path: str, methods=None, **kwargs):
        methods = methods or ["GET"]

        def decorator(func: Callable[..., Any]):
            rule = self._convert_path(path, func)
            endpoint = f"{self.bp.name}_{func.__name__}"
            self.bp.add_url_rule(rule, endpoint, self._wrap_function(func), methods=methods)
            return func

        return decorator

    def get(self, path: str, **kwargs):
        return self.route(path, methods=["GET"], **kwargs)

    def post(self, path: str, **kwargs):
        return self.route(path, methods=["POST"], **kwargs)

    def put(self, path: str, **kwargs):
        return self.route(path, methods=["PUT"], **kwargs)

    def delete(self, path: str, **kwargs):
        return self.route(path, methods=["DELETE"], **kwargs)

    def patch(self, path: str, **kwargs):
        return self.route(path, methods=["PATCH"], **kwargs)

    def options(self, path: str, **kwargs):
        return self.route(path, methods=["OPTIONS"], **kwargs)


class Templates:
    def __init__(self, app):
        self.app = app

    def TemplateResponse(self, template_name: str, context: dict, status_code: int = 200):
        response = make_response(render_template(template_name, **context), status_code)
        return response


def send_from_uploads(directory, filename):
    return send_from_directory(directory, filename)


def http_exception_to_response(exc: HTTPException):
    """Convert FastAPI-style HTTPException to a Flask response."""
    detail = exc.detail
    if flask_request.path.startswith("/api/"):
        payload = detail if isinstance(detail, dict) else {"detail": detail}
        response = make_response(jsonify(payload), exc.status_code)
        for key, value in (exc.headers or {}).items():
            response.headers[key] = value
        return response
    abort(exc.status_code, description=detail if isinstance(detail, str) else str(detail))


def register_error_handlers(app) -> None:
    """Map HTTPException to JSON responses on /api/ routes."""

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        return http_exception_to_response(exc)
