// Post editor enhancements - SEO preview, auto-save, etc.

document.addEventListener('DOMContentLoaded', function() {
    const titleInput = document.getElementById('title');
    const contentTextarea = document.getElementById('content');
    const excerptTextarea = document.getElementById('excerpt');

    if (titleInput && contentTextarea) {
        // Auto-generate excerpt from content
        if (excerptTextarea && !excerptTextarea.value) {
            contentTextarea.addEventListener('blur', function() {
                if (!excerptTextarea.value) {
                    const text = contentTextarea.value
                        .replace(/<[^>]+>/g, '')
                        .replace(/[#*`_~\[\]()!]/g, '')
                        .trim();
                    excerptTextarea.value = text.substring(0, 200);
                }
            });
        }
    }
});
