/* ============================================
   МЯТА — Кастомный JS для админки
   ============================================ */

document.addEventListener('DOMContentLoaded', function() {

    // --- Переключатель темы (совместим с jazzmin) ---
    const THEME_KEY = 'mint_admin_theme';

    function getPreferredTheme() {
        const saved = localStorage.getItem(THEME_KEY);
        if (saved) return saved;
        return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute('data-bs-theme', theme);
        localStorage.setItem(THEME_KEY, theme);
        localStorage.setItem('jazzmin-theme-mode', theme);
        updateToggleIcon(theme);
    }

    function updateToggleIcon(theme) {
        const btn = document.querySelector('.theme-toggle');
        if (btn) {
            btn.innerHTML = theme === 'dark' ? '&#9728;' : '&#9790;';
            btn.title = theme === 'dark' ? 'Переключить на светлую тему' : 'Переключить на тёмную тему';
        }
    }

    function toggleTheme() {
        const current = document.documentElement.getAttribute('data-bs-theme') || 'light';
        const next = current === 'dark' ? 'light' : 'dark';
        applyTheme(next);
    }

    // Создаём кнопку переключения
    const toggleBtn = document.createElement('button');
    toggleBtn.className = 'theme-toggle';
    toggleBtn.type = 'button';
    toggleBtn.setAttribute('aria-label', 'Переключить тему');
    toggleBtn.addEventListener('click', toggleTheme);
    document.body.appendChild(toggleBtn);

    // Применяем сохранённую тему
    applyTheme(getPreferredTheme());

    // --- Улучшение ссылок: делаем их кликабельными кнопками ---
    function enhanceLinks() {
        // Ссылки в таблицах списков
        document.querySelectorAll('#result_list tbody td a').forEach(function(link) {
            if (!link.closest('.button-link')) {
                link.classList.add('button-link');
            }
        });

        // Ссылки в хлебных крошках
        document.querySelectorAll('.breadcrumbs a').forEach(function(link) {
            link.classList.add('button-link');
        });

        // Последняя крошка — текущая страница (белая в тёмной теме)
        document.querySelectorAll('.breadcrumbs').forEach(function(bc) {
            // Убираем старые метки
            bc.querySelectorAll('.current, .current-page').forEach(function(el) {
                el.classList.remove('current', 'current-page');
            });
            // Ищем последний DOM-элемент (не текстовый узел)
            const children = bc.childNodes;
            let lastEl = null;
            for (let i = children.length - 1; i >= 0; i--) {
                if (children[i].nodeType === 1) {
                    lastEl = children[i];
                    break;
                }
            }
            if (lastEl) {
                lastEl.classList.add('current-page');
            }
        });

        // Убираем маркеры списков в object-tools
        document.querySelectorAll('.object-tools ul').forEach(function(ul) {
            ul.style.listStyle = 'none';
            ul.style.paddingLeft = '0';
        });
    }

    enhanceLinks();

    // Наблюдатель за динамическими изменениями DOM
    const observer = new MutationObserver(function() {
        enhanceLinks();
    });

    observer.observe(document.body, {
        childList: true,
        subtree: true,
    });

    // --- Превью изображений ---
    // Модальное окно
    const modal = document.createElement('div');
    modal.className = 'image-modal';
    modal.innerHTML = '<span class="close-modal">&times;</span><img src="" alt="Просмотр">';
    document.body.appendChild(modal);

    const modalImg = modal.querySelector('img');
    const closeBtn = modal.querySelector('.close-modal');

    function openImageModal(src) {
        modalImg.src = src;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }

    function closeImageModal() {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }

    closeBtn.addEventListener('click', closeImageModal);
    modal.addEventListener('click', function(e) {
        if (e.target === modal) closeImageModal();
    });
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') closeImageModal();
    });

    // Превью для file input
    function setupFileInputPreview(input) {
        if (input.dataset.previewSetup) return;
        input.dataset.previewSetup = 'true';

        const wrapper = document.createElement('div');
        wrapper.className = 'image-preview-container';
        input.parentNode.insertBefore(wrapper, input.nextSibling);

        const preview = document.createElement('img');
        preview.style.display = 'none';
        preview.alt = 'Превью';
        wrapper.appendChild(preview);

        preview.addEventListener('click', function() {
            if (this.src) openImageModal(this.src);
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

    // Все file input
    document.querySelectorAll('input[type="file"]').forEach(setupFileInputPreview);

    // Существующие изображения
    document.querySelectorAll('#content-main img').forEach(function(img) {
        if (!img.closest('.image-preview-container') && !img.closest('.theme-toggle')) {
            img.style.cursor = 'pointer';
            img.addEventListener('click', function() {
                openImageModal(this.src);
            });
        }
    });

    // Динамические инлайны
    if (typeof django !== 'undefined' && django.jQuery) {
        django.jQuery(document).on('formset:added', function(event, $row) {
            $row.find('input[type="file"]').each(function() {
                setupFileInputPreview(this);
            });
        });
    }

    // --- Подсветка остатков в таблицах ---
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
