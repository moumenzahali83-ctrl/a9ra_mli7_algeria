/* Light waves behind the cursor, "dive" page transitions, and the AI loading circle. */
(() => {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const main = document.querySelector('main');

  /* ── 1. light waves ───────────────────────────── */
  if (!calm) {
    const canvas = document.createElement('canvas');
    canvas.id = 'waves';
    canvas.setAttribute('aria-hidden', 'true');
    document.body.append(canvas);
    const ctx = canvas.getContext('2d');
    let waves = [], target = null, glow = null, last = null, frame = 0, movedAt = 0;

    const resize = () => {
      const scale = Math.min(devicePixelRatio || 1, 2);
      canvas.width = innerWidth * scale;
      canvas.height = innerHeight * scale;
      ctx.setTransform(scale, 0, 0, scale, 0, 0);
    };
    resize();
    addEventListener('resize', resize);

    const draw = now => {
      ctx.clearRect(0, 0, innerWidth, innerHeight);
      // soft light that trails the cursor and fades once it rests
      glow.x += (target.x - glow.x) * .16;
      glow.y += (target.y - glow.y) * .16;
      const strength = Math.max(0, 1 - (now - movedAt) / 1200);
      const light = ctx.createRadialGradient(glow.x, glow.y, 0, glow.x, glow.y, 110);
      light.addColorStop(0, `rgba(190,170,245,${.22 * strength})`);
      light.addColorStop(1, 'rgba(190,170,245,0)');
      ctx.fillStyle = light;
      ctx.fillRect(glow.x - 110, glow.y - 110, 220, 220);
      // expanding rings
      waves = waves.filter(w => now - w.born < 900);
      for (const w of waves) {
        const age = Math.max(0, (now - w.born) / 900);
        for (const offset of [0, 14]) {
          ctx.beginPath();
          ctx.arc(w.x, w.y, 6 + age * 60 + offset, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(205,190,255,${(1 - age) * (offset ? .16 : .36)})`;
          ctx.lineWidth = 2;
          ctx.shadowBlur = 12;
          ctx.shadowColor = '#b9a6e8';
          ctx.stroke();
        }
      }
      ctx.shadowBlur = 0;
      frame = (waves.length || strength > 0) ? requestAnimationFrame(draw) : 0;  // sleep when idle
    };

    addEventListener('pointermove', e => {
      target = { x: e.clientX, y: e.clientY };
      glow = glow || { ...target };
      movedAt = performance.now();
      if (!last || Math.hypot(target.x - last.x, target.y - last.y) > 34) {
        waves.push({ ...target, born: movedAt });
        last = target;
      }
      if (!frame) frame = requestAnimationFrame(draw);
    }, { passive: true });
  }

  /* ── 2. dive between pages ────────────────────── */
  const isDownload = a => a.hasAttribute('download') || /\/word$/.test(a.pathname);
  const diveOut = () => { if (!calm) main.classList.add('dive-out'); };

  document.addEventListener('click', e => {
    const a = e.target.closest('a[href]');
    if (!a || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || a.target ||
        a.origin !== location.origin || a.getAttribute('href').startsWith('#') || isDownload(a)) return;
    e.preventDefault();
    diveOut();
    setTimeout(() => { location.href = a.href; }, calm ? 0 : 260);
  });

  /* ── 3. loading circle while the AI works ─────── */
  const loader = document.getElementById('ai-loader');
  const percent = loader && loader.querySelector('span');
  let submitting = false;

  const show = (busy, progress) => {
    loader.hidden = !busy;
    percent.textContent = progress == null ? '' : progress + '%';
    loader.style.setProperty('--done', progress || 0);
  };

  async function poll() {
    if (submitting) return;
    try {
      const reply = await fetch('/ai/status', { cache: 'no-store' });
      if (!reply.ok || reply.redirected) return show(false);
      const data = await reply.json();
      if (submitting) return;
      show(data.busy, data.progress);
      if (data.busy) setTimeout(poll, 2000);
    } catch (err) {
      setTimeout(poll, 5000);
    }
  }

  // runs after the form's own checks, so cancelled submits are ignored
  addEventListener('submit', e => {
    if (e.defaultPrevented) return;
    const form = e.target;
    const callsAI = form.id === 'wizard' || (e.submitter && ['ai', 'regen'].includes(e.submitter.value)) ||
                    /\/retry$/.test(form.getAttribute('action') || '');
    if (callsAI && loader) { submitting = true; show(true); }
    diveOut();
  });

  // coming back with the browser's Back button must not leave the page faded
  addEventListener('pageshow', () => {
    submitting = false;
    main.classList.remove('dive-out');
    if (loader) poll();
  });
})();
