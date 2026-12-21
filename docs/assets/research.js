// Progressive enhancement: code remains readable without JavaScript.
document.querySelectorAll('.code-block').forEach(block => {
    const button = block.querySelector('.copy-code');
    const code = block.querySelector('code');
    if (!button || !code) return;
    button.hidden = false;
    button.addEventListener('click', async () => {
        try {
            if (navigator.clipboard && window.isSecureContext) {
                await navigator.clipboard.writeText(code.textContent);
            } else {
                const selection = window.getSelection(), range = document.createRange();
                range.selectNodeContents(code);
                selection.removeAllRanges();
                selection.addRange(range);
                if (!document.execCommand('copy')) throw new Error('Copy unavailable');
                selection.removeAllRanges();
            }
            button.textContent = 'Copied';
        } catch {
            button.textContent = 'Select text to copy';
        }
        setTimeout(() => { button.textContent = 'Copy'; }, 2000);
    });
});
