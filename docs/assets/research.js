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

// Both central guides use the same copyable command selector.
document.querySelectorAll('.command-picker').forEach(picker => {
    const problem = picker.querySelector('select[name="problem"]');
    const model = picker.querySelector('select[name="model"]');
    const platform = picker.querySelector('select[name="platform"]');
    const output = picker.querySelector('pre code');
    const message = picker.querySelector('.command-message');
    const mode = picker.dataset.commandMode;
    const requested = new URLSearchParams(location.search).get('problem');
    if (requested && Array.from(problem.options).some(option => option.value === requested)) problem.value = requested;
    const render = () => {
        const selected = problem.options[problem.selectedIndex];
        const prefix = platform.value === 'docker' ? 'bash tools/run_linux_batch.sh' : 'python tools/batch_reproduce.py';
        const chosenModel = model.value === 'both' ? '' : ' --model ' + model.value;
        output.textContent = prefix + ' --mode ' + mode + ' --challenge ' + selected.dataset.challenge + chosenModel + ' --problem ' + selected.dataset.problem;
        const needsLinux = model.value === 'both' ? selected.dataset.linuxChatgpt === 'true' || selected.dataset.linuxClaude === 'true' : (model.value === 'chatgpt' ? selected.dataset.linuxChatgpt : selected.dataset.linuxClaude) === 'true';
        message.textContent = platform.value === 'docker'
            ? 'Run on a computer with a working Docker installation. For expensive optimization, a physical Linux x86-64 host is preferable.'
            : needsLinux ? 'The selected recipe requires Linux x86-64; use Linux, WSL 2 or the Docker option rather than native macOS.' : 'Run in a Conda-enabled terminal in the repository root.';
        if (mode === 'full' && selected.dataset.challenge === '12' && model.value !== 'chatgpt') {
            message.textContent += ' Claude’s optimization requires a compatible AVX-512 Linux CPU.';
        }
    };
    [problem, model, platform].forEach(el => el.addEventListener('change', render));
    render();
});
