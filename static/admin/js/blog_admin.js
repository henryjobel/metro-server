document.addEventListener('DOMContentLoaded', function() {
    console.log("--------------------- Blog Admin JS Loaded -------------------");
    
    // Only run on blog change form
    const blogForm = document.querySelector('#blog_form');
    if (!blogForm) return;

    // Create dropzone container only if it doesn't exist
    if (!document.querySelector('#image-dropzone')) {
        const dropzoneContainer = document.createElement('div');
        dropzoneContainer.innerHTML = `
            <div class="dropzone" id="image-dropzone">
                <div class="dz-message">Drop images here or click to upload</div>
            </div>
        `;
        const submitRow = document.querySelector('.submit-row');
        if (submitRow) {
            submitRow.before(dropzoneContainer);
        }
    }

    // Get CSRF token safely
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
    if (!csrfToken) {
        console.error('CSRF token not found');
        return;
    }

    // Get blog ID safely (works for both add and change forms)
    const blogIdInput = document.querySelector('#id_id');
    const blogId = blogIdInput ? blogIdInput.value : 'new';

    // Initialize Dropzone only if not already initialized
    if (!Dropzone.instances.some(instance => instance.element.id === "image-dropzone")) {
        const dropzone = new Dropzone("#image-dropzone", {
            url: window.location.pathname.endsWith('/upload_image/') 
                ? window.location.pathname 
                : window.location.pathname + 'upload_image/',
            paramName: "file",
            maxFilesize: 5, // MB
            acceptedFiles: "image/*",
            addRemoveLinks: true,
            autoProcessQueue: true,
            headers: {
                'X-CSRFToken': csrfToken,
            },
            params: {
                'blog_id': blogId,
            }
        });

        // Handle successful upload
        dropzone.on("success", function(file, response) {
            console.log(response.error,'response')
            if (!response.success) {
                this.removeFile(file);
                alert(response.error || 'Error uploading file');
            } else {
                // Reload the page to show new images in the inline
                window.location.reload();
            }
        });

        dropzone.on("error", function(file, errorMessage, xhr) {
            console.error('Dropzone error:', {
                file: file.name,
                message: errorMessage,
                status: xhr?.status,
                response: xhr?.responseText
            });
            this.removeFile(file);
            alert(`Upload failed: ${errorMessage}\nStatus: ${xhr?.status}`);
        });
    }
});