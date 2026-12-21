// Stack 在 DOMContentLoaded 前完成画廊分组。只处理构建时缺少尺寸的正文图。
document.addEventListener('DOMContentLoaded', () => {
    const images = document.querySelectorAll<HTMLImageElement>(
        '.article-content figure.gallery-image img.gallery-image:not([width])'
    );
    for (const img of images) {
        const figure = img.closest('figure')!;
        const link = img.closest('a.image-link');
        if (!link) continue;

        // 在尺寸可用前保留普通链接，避免 PhotoSwipe 读取无效的宽高。
        link.classList.remove('image-link');
        link.removeAttribute('data-pswp-width');
        link.removeAttribute('data-pswp-height');

        const applySize = () => {
            const { naturalWidth: width, naturalHeight: height } = img;
            if (!width || !height) return;

            img.width = width;
            img.height = height;
            figure.style.flexGrow = String(Math.floor(width * 100 / height));
            figure.style.flexBasis = Math.floor(width * 240 / height) + 'px';
            link.setAttribute('data-pswp-width', String(width));
            link.setAttribute('data-pswp-height', String(height));
            link.classList.add('image-link');
        };

        if (img.complete) applySize();
        else img.addEventListener('load', applySize, { once: true });
    }
});
