/* Interactive dotted globe. Drag or swipe to turn it, tap to spin it. Arrow keys work too.
   Continent outlines are deliberately simplified (decoration, not a map): [lon, lat, lon, lat, ...] */
(() => {
  const canvas = document.getElementById('globe');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const LAND = [
    // Africa
    [-17,15,-17,21,-13,28,-9,31,-6,36,3,37,11,37,11,33,20,31,25,32,34,31,37,22,43,12,51,12,48,5,40,-3,40,-11,35,-20,33,-26,27,-34,18,-34,12,-18,14,-12,9,-1,9,4,3,6,-8,4,-13,8],
    // Europe and Asia
    [-9,37,-9,43,-2,44,-2,48,-5,48,2,51,8,54,8,57,11,56,11,54,19,55,24,57,24,59,30,60,22,60,22,65,18,60,19,59,16,56,11,59,5,59,5,62,12,66,19,70,28,71,41,67,33,66,44,68,60,69,68,69,73,73,87,75,105,78,114,74,130,71,141,73,160,70,180,69,180,65,163,60,162,56,156,51,156,57,162,60,143,59,135,55,141,52,135,43,129,42,129,35,126,34,126,39,121,39,118,39,122,37,119,35,122,30,120,27,110,21,108,21,109,12,105,9,100,13,99,8,104,1,101,2,98,8,98,16,94,16,90,22,87,21,80,15,80,10,77,8,73,17,72,21,67,25,57,25,50,30,48,30,52,24,56,26,60,22,52,17,43,13,35,28,34,31,36,36,30,36,27,37,26,40,29,41,33,42,41,41,37,45,31,46,28,44,28,41,23,40,23,37,20,40,13,46,12,44,18,40,16,38,10,44,3,43,-1,38,-5,36],
    // North America
    [-168,66,-156,71,-128,70,-95,69,-82,70,-82,62,-94,59,-92,57,-82,55,-79,51,-77,62,-65,60,-56,52,-65,50,-60,46,-70,43,-76,35,-81,31,-80,25,-83,29,-90,30,-97,28,-97,22,-94,18,-87,21,-88,16,-83,15,-83,9,-77,8,-80,7,-87,13,-105,20,-110,23,-112,29,-115,30,-117,33,-124,40,-124,48,-135,58,-150,61,-162,55,-158,58,-165,60],
    // South America
    [-80,8,-72,12,-62,10,-52,5,-50,0,-35,-5,-39,-15,-48,-25,-58,-35,-62,-39,-65,-45,-69,-52,-74,-52,-73,-40,-71,-30,-70,-18,-76,-14,-81,-5,-78,2],
    // Australia
    [114,-22,114,-34,118,-35,129,-32,138,-35,141,-38,150,-37,153,-28,146,-19,142,-11,140,-17,136,-12,131,-12,122,-17],
    [-73,78,-60,82,-30,83,-20,77,-22,70,-43,60,-52,65,-55,71],          // Greenland
    [-5,50,1,51,1,53,-3,58,-6,57,-3,54,-5,52], [-10,52,-6,52,-6,55,-10,54], // Britain, Ireland
    [-24,64,-14,64,-14,66,-24,66],                                       // Iceland
    [44,-16,50,-15,47,-25,44,-24],                                       // Madagascar
    [130,31,135,34,141,35,142,40,141,41,139,38,133,35,130,34], [140,42,145,43,142,45], // Japan
    [95,5,104,-3,106,-6,102,-4], [105,-6,115,-8,114,-9,106,-7],          // Sumatra, Java
    [109,1,117,7,119,1,116,-4,110,-3], [119,1,125,1,121,-2,123,-5,120,-5], // Borneo, Sulawesi
    [131,-1,141,-2,150,-10,143,-9,138,-7],                               // New Guinea
    [120,18,122,18,124,13,121,14], [122,7,126,9,126,6],                  // Philippines
    [80,10,82,7,80,6], [120,25,122,25,121,22],                           // Sri Lanka, Taiwan
    [173,-35,178,-38,175,-41], [172,-41,174,-42,167,-46],                // New Zealand
    [-85,22,-74,20,-80,23],                                              // Cuba
    [-180,-90,-180,-78,-120,-74,-60,-70,-30,-75,0,-70,60,-67,120,-67,180,-78,180,-90] // Antarctica
  ];

  function inside(lon, lat, poly) {
    let hit = false;
    for (let i = 0, j = poly.length - 2; i < poly.length; j = i, i += 2) {
      const x1 = poly[i], y1 = poly[i + 1], x2 = poly[j], y2 = poly[j + 1];
      if ((y1 > lat) !== (y2 > lat) && lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1) hit = !hit;
    }
    return hit;
  }

  const RAD = Math.PI / 180, dots = [];
  for (let lat = -84; lat <= 84; lat += 1.9) {
    const step = 1.9 / Math.cos(lat * RAD);          // even spacing towards the poles
    for (let lon = -180; lon < 180; lon += step)
      if (LAND.some(p => inside(lon, lat, p)))
        dots.push([lon * RAD, Math.sin(lat * RAD), Math.cos(lat * RAD)]);
  }

  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const idle = calm ? 0 : .0025;
  let lon = 110 * RAD, tilt = 12 * RAD, speed = idle, drag = null, size = 0, frame = 0, visible = true;

  function draw() {
    const scale = Math.min(devicePixelRatio || 1, 2), width = canvas.clientWidth;
    if (!width) return;
    if (size !== width * scale) { size = width * scale; canvas.width = canvas.height = size; }
    const c = size / 2, r = size * .43;
    ctx.clearRect(0, 0, size, size);

    // soft halo so the dark planet stands out on black
    const halo = ctx.createRadialGradient(c, c, r * .96, c, c, r * 1.16);
    halo.addColorStop(0, 'rgba(150,120,220,.55)');
    halo.addColorStop(1, 'rgba(150,120,220,0)');
    ctx.fillStyle = halo;
    ctx.beginPath(); ctx.arc(c, c, r * 1.16, 0, 7); ctx.fill();

    ctx.fillStyle = '#19102B';
    ctx.beginPath(); ctx.arc(c, c, r, 0, 7); ctx.fill();
    const rim = ctx.createRadialGradient(c, c, r * .7, c, c, r);
    rim.addColorStop(0, 'rgba(120,90,190,0)');
    rim.addColorStop(1, 'rgba(150,120,220,.35)');
    ctx.fillStyle = rim; ctx.fill();

    const st = Math.sin(tilt), ct = Math.cos(tilt), dot = Math.max(1, r * .0075);
    ctx.fillStyle = '#e6defa';
    for (const [l, sin, cos] of dots) {
      const d = l - lon;
      const depth = st * sin + ct * cos * Math.cos(d);
      if (depth <= 0) continue;                       // far side
      ctx.globalAlpha = .2 + .8 * depth;
      ctx.beginPath();
      ctx.arc(c + r * cos * Math.sin(d), c - r * (ct * sin - st * cos * Math.cos(d)), dot * (.55 + .45 * depth), 0, 7);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  function tick() {
    if (!drag) {
      lon += speed;
      speed += (idle - speed) * .02;                  // a flick slows back to the gentle spin
    }
    draw();
    frame = visible && !document.hidden && (drag || Math.abs(speed) > .0002) ? requestAnimationFrame(tick) : 0;
  }
  const wake = () => { if (!frame) frame = requestAnimationFrame(tick); };

  canvas.addEventListener('pointerdown', e => {
    drag = { x: e.clientX, y: e.clientY, moved: 0 };
    try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
    speed = 0;
    wake();
  });
  canvas.addEventListener('pointermove', e => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y, per = 2.4 / canvas.clientWidth;
    lon -= dx * per;
    tilt = Math.max(-1.1, Math.min(1.1, tilt + dy * per));
    speed = -dx * per;
    drag = { x: e.clientX, y: e.clientY, moved: drag.moved + Math.abs(dx) + Math.abs(dy) };
  });
  const release = e => {
    if (!drag) return;
    if (e.type === 'pointerup' && drag.moved < 6) speed = .12;   // a simple touch spins it
    drag = null;
    wake();
  };
  canvas.addEventListener('pointerup', release);
  canvas.addEventListener('pointercancel', release);
  canvas.addEventListener('keydown', e => {
    const turn = { ArrowLeft: [.2, 0], ArrowRight: [-.2, 0], ArrowUp: [0, .15], ArrowDown: [0, -.15] }[e.key];
    if (turn) { lon += turn[0]; tilt = Math.max(-1.1, Math.min(1.1, tilt + turn[1])); }
    else if (e.key === 'Enter' || e.key === ' ') speed = .12;
    else return;
    e.preventDefault();
    wake();
  });

  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; if (visible) wake(); }).observe(canvas);
  document.addEventListener('visibilitychange', wake);
  addEventListener('resize', () => { draw(); wake(); });
  draw();
  wake();
})();
