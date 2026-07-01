/* МЯТА — Превью изображений в админке Django */

document.addEventListener('DOMContentLoaded', function() {

    // --- Модальное окно для полноразмерного просмотра ---
    const modal = document.createElement('div');
    modal.className = 'image-modal';
    modal.innerHTML = '<span class="close-modal">&times;</span><img src="" alt="Preview">';
    document.body.appendChild(modal);

    const modalImg = modal.querySelector('img');
    const closeBtn = modal.querySelector('.close-modal');

    function openModal(src) {
        modalImg.src = src;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }

    function closeModal() {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }

    closeBtn.addEventListener('click', closeModal);
    modal.addEventListener('click', function(e) {
        if (e.target === modal) closeModal();
    });
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') closeModal();
    });

    // --- Превью для полей file input ---
    function setupFileInputPreview(input) {
        const wrapper = document.createElement('div');
        wrapper.className = 'image-preview-container';
        input.parentNode.insertBefore(wrapper, input.nextSibling);

        const preview = document.createElement('img');
        preview.style.display = 'none';
        preview.alt = 'Превью';
        wrapper.appendChild(preview);

        preview.addEventListener('click', function() {
            if (this.src) openModal(this.src);
        });

        input.addEventListener('change', function() {
            const file = this.files[0];
            if (file && file.type.startsWith('image/')) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    preview.src = e.target.result;
                    preview.style.display = 'block';
                };
                reader.readAsDataURL(file);
            } else {
                preview.style.display = 'none';
                preview.src = '';
            }
        });
    }

    // --- Превью для существующих изображений ---
    function setupExistingImagePreview(img) {
        img.style.cursor = 'pointer';
        img.style.transition = 'transform 0.2s';
        img.addEventListener('click', function() {
            openModal(this.src);
        });
        img.addEventListener('mouseenter', function() {
            this.style.transform = 'scale(1.03)';
        });
        img.addEventListener('mouseleave', function() {
            this.style.transform = 'scale(1)';
        });
    }

    // --- Инициализация ---
    // Все file input в админке
    document.querySelectorAll('input[type="file"]').forEach(setupFileInputPreview);

    // Все существующие изображения в админке
    document.querySelectorAll('.field-image img, .field-image img, .thumbnail, .help img').forEach(setupExistingImagePreview);

    // Изображения в инлайн-формах
    document.querySelectorAll('.inline-group img[src*="media"], .inline-group img[src*="upload"]').forEach(setupExistingImagePreview);

    // Все img с src содержащим /media/ или /static/ в админке
    document.querySelectorAll('#content-main img').forEach(function(img) {
        if (!img.closest('.image-preview-container')) {
            setupExistingImagePreview(img);
        }
    });

    // --- Динамические инлайны (Django admin) ---
    if (typeof django !== 'undefined' && django.jQuery) {
        django.jQuery(document).on('formset:added', function(event, $row) {
            $row.find('input[type="file"]').each(function() {
                setupFileInputPreview(this);
            });
        });
    }

    // --- Подсветка низких остатков ---
    document.querySelectorAll('#result_list td').forEach(function(td) {
        const text = td.textContent.trim();
        if (/^\d+$/.test(text)) {
            const val = parseInt(text, 10);
            if (val === 0) {
                td.style.color = '#c62828';
                td.style.fontWeight = '600';
            } else if (val <= 3) {
                td.style.color = '#e65100';
                td.style.fontWeight = '500';
            }
        }
    });

});
