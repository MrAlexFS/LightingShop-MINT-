(() => {
    const body = document.body;
    // Выезжающая панель для телефонов и планшетов лежит вне шапки.
    const menu = document.querySelector('[data-menu-mobile]') || document.querySelector('[data-menu]');
    const menuToggle = document.querySelector('[data-menu-toggle]');
    const backdrop = document.querySelector('[data-menu-backdrop]');

    let lockedScroll = 0;

    const setMenu = (open) => {
        if (!menu || !menuToggle || !backdrop) return;
        menu.classList.toggle('is-open', open);
        menuToggle.classList.toggle('is-open', open);
        backdrop.classList.toggle('is-open', open);

        // Блокируем прокрутку фона: фиксируем body на текущей позиции прокрутки.
        if (open) {
            lockedScroll = window.scrollY || window.pageYOffset || 0;
            body.style.setProperty('--menu-scroll-offset', `-${lockedScroll}px`);
            body.classList.add('menu-open');
        } else if (body.classList.contains('menu-open')) {
            body.classList.remove('menu-open');
            body.style.removeProperty('--menu-scroll-offset');
            window.scrollTo(0, lockedScroll);
        }

        menuToggle.setAttribute('aria-expanded', String(open));

        const label = menuToggle.querySelector('.sr-only');
        if (label) label.textContent = open ? 'Закрыть меню' : 'Открыть меню';
    };

    menuToggle?.addEventListener('click', () => {
        setMenu(menuToggle.getAttribute('aria-expanded') !== 'true');
    });
    backdrop?.addEventListener('click', () => setMenu(false));
    menu?.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => setMenu(false)));
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') setMenu(false);
    });
    window.addEventListener('resize', () => {
        if (window.innerWidth > 1050) setMenu(false);
    });

    document.querySelectorAll('[data-alert-close]').forEach((button) => {
        button.addEventListener('click', () => button.closest('.alert')?.remove());
    });

    document.querySelectorAll('[data-gallery]').forEach((gallery) => {
        const mainImage = gallery.querySelector('[data-gallery-main]');
        gallery.querySelectorAll('[data-gallery-thumb]').forEach((thumb) => {
            thumb.addEventListener('click', () => {
                if (!mainImage || !thumb.dataset.image) return;
                mainImage.src = thumb.dataset.image;
                gallery.querySelectorAll('[data-gallery-thumb]').forEach((item) => item.classList.remove('is-active'));
                thumb.classList.add('is-active');
            });
        });
    });

    document.querySelectorAll('[data-quantity-form]').forEach((form) => {
        const input = form.querySelector('input[name="quantity"]');
        let submitTimer;
        const submit = () => {
            window.clearTimeout(submitTimer);
            submitTimer = window.setTimeout(() => form.requestSubmit(), 180);
        };

        form.querySelectorAll('[data-quantity]').forEach((button) => {
            button.addEventListener('click', () => {
                if (!input) return;
                const min = Number(input.min || 0);
                const max = input.max ? Number(input.max) : Number.POSITIVE_INFINITY;
                const delta = button.dataset.quantity === 'plus' ? 1 : -1;
                input.value = String(Math.min(max, Math.max(min, Number(input.value || 0) + delta)));
                submit();
            });
        });
        input?.addEventListener('change', submit);
    });

    const deliverySelect = document.querySelector('select[name="delivery_method"]');
    const addressGroup = document.querySelector('[data-delivery-address]');
    if (deliverySelect && addressGroup) {
        const syncDeliveryFields = () => {
            const pickup = deliverySelect.value === 'pickup';
            addressGroup.hidden = pickup;
            const textarea = addressGroup.querySelector('textarea');
            if (textarea) textarea.required = !pickup;
        };
        deliverySelect.addEventListener('change', syncDeliveryFields);
        syncDeliveryFields();
    }
})();
