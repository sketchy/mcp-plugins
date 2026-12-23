(function(){
  // The arrow is horizontal and comes from the left, unless the symbol sits near the
  // sketch's left edge (x < 15%), where there is no room for a tail. Then it comes
  // from the right. The rule depends only on the symbol's x, so front and back match.
  var EDGE = 15;

  function fromRight(box){
    return parseFloat(box.getAttribute('data-x')) < EDGE;
  }

  // sx, sy are measured from the image's top-left. ox, oy are the image's own offset
  // inside the box (0,0 on the front, where the image is pinned to the box; the centring
  // and padding offset on the back). The SVG is sized to the image and placed at that
  // offset, so arrow coordinates and symbol coordinates always share the image's frame.
  function drawArrow(box, sx, sy, cw, ch, L, ox, oy){
    box.querySelectorAll('.arrow').forEach(function(e){ e.remove(); });
    sy = Math.min(ch - 12, Math.max(12, sy));          // keep the head inside the frame
    var right = fromRight(box);
    var tx = right ? Math.min(cw - 4, sx + L) : Math.max(4, sx - L);
    var ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('class', 'arrow'); svg.setAttribute('width', cw); svg.setAttribute('height', ch);
    svg.style.position = 'absolute'; svg.style.left = (ox || 0) + 'px'; svg.style.top = (oy || 0) + 'px'; svg.style.pointerEvents = 'none';
    var dir = right ? -1 : 1, s = L / 64, gap = 5 * s;
    var ex = sx - dir * gap, hx = ex - dir * 16 * s;
    var p1 = [hx, sy - 10 * s], p2 = [hx, sy + 10 * s];
    function line(w, c){
      var l = document.createElementNS(ns, 'line');
      l.setAttribute('x1', tx); l.setAttribute('y1', sy); l.setAttribute('x2', hx); l.setAttribute('y2', sy);
      l.setAttribute('stroke', c); l.setAttribute('stroke-width', w * s); l.setAttribute('stroke-linecap', 'round');
      svg.appendChild(l);
    }
    function head(w, c){
      var g = document.createElementNS(ns, 'polygon');
      g.setAttribute('points', ex + ',' + sy + ' ' + p1.join(',') + ' ' + p2.join(','));
      g.setAttribute('fill', '#0B84FF'); g.setAttribute('stroke', c); g.setAttribute('stroke-width', w * s);
      g.setAttribute('stroke-linejoin', 'round');
      svg.appendChild(g);
    }
    line(10, '#fff'); head(4, '#fff'); line(5, '#0B84FF'); head(0, '#0B84FF');
    box.appendChild(svg);
  }

  // Until the image has real dimensions, draw nothing: an arrow drawn over a not-yet-
  // loaded image is stranded over blank space and can point at the wrong spot once the
  // image arrives. layoutCrop/layoutSketch are only called once ready() has fired.
  function clearArrow(box){
    box.querySelectorAll('.arrow').forEach(function(e){ e.remove(); });
  }

  // Card apps ship their own image rules. Anki's reviewer has img{max-width:100%;max-height:95vh},
  // which squashes the 3x close-up whenever the window is shorter than it (most laptops, and any
  // zoom above 100%), so the image stops short of the frame and the arrow misses. Lift every such
  // cap inline with !important, which outranks any app stylesheet.
  function uncap(img){
    img.style.setProperty('max-width', 'none', 'important');
    img.style.setProperty('max-height', 'none', 'important');
  }

  // Front: a 3x close-up centred on the symbol, clamped to the image edges.
  function layoutCrop(box){
    var img = box.querySelector('img'); if (!img || !img.naturalWidth) return;
    var x = parseFloat(box.getAttribute('data-x')) / 100, y = parseFloat(box.getAttribute('data-y')) / 100;
    var cw = box.clientWidth, ch = box.clientHeight;
    if (!cw || !ch) return;                            // box not laid out yet
    uncap(img);
    var iw = cw * 3, ih = iw * img.naturalHeight / img.naturalWidth;
    if (ih < ch){ ih = ch; iw = ih * img.naturalWidth / img.naturalHeight; }
    img.style.width = iw + 'px'; img.style.height = ih + 'px';
    // Place everything from the size the image was actually drawn at, in case a rule we could not
    // lift still changed it.
    if (img.offsetWidth && img.offsetHeight){ iw = img.offsetWidth; ih = img.offsetHeight; }
    var px = x * iw, py = y * ih;
    var left = Math.min(0, Math.max(cw - iw, cw / 2 - px));
    var top = Math.min(0, Math.max(ch - ih, ch / 2 - py));
    img.style.left = left + 'px'; img.style.top = top + 'px';
    // The crop image is pinned to the box at (left, top) and the SVG is sized to the box,
    // so arrow coords are already in the box frame: offset is 0.
    drawArrow(box, left + px, top + py, cw, ch, 64, 0, 0);
  }

  // Back: the full sketch, with the same arrow scaled to its width. The image is laid out
  // by the card's own CSS (often centred, with padding), so it does NOT sit at the box's
  // top-left. We size the SVG to the image and shift it by the image's offset within the
  // box, then draw the symbol at (x*w, y*h) in the image's own frame. Earlier this drew
  // against the box origin, so every arrow landed left and up of its symbol by the centring
  // offset, worse when zoomed; sharing the image's frame removes that drift.
  function layoutSketch(box){
    var img = box.querySelector('img'); if (!img || !img.naturalWidth) return;
    uncap(img);                                        // keep the full sketch at its true shape
    var w = img.clientWidth, h = img.clientHeight;
    if (!w || !h) return;                              // image not laid out yet
    if (getComputedStyle(box).position === 'static') box.style.position = 'relative';
    var ox = img.offsetLeft, oy = img.offsetTop;       // image's own origin inside the box
    var x = parseFloat(box.getAttribute('data-x')) / 100, y = parseFloat(box.getAttribute('data-y')) / 100;
    drawArrow(box, x * w, y * h, w, h, Math.max(40, w * 0.07), ox, oy);
  }

  // Run fn as soon as the box AND its image have real dimensions, re-run on every later
  // image load and on resize, and keep polling until ready (the image streams from
  // Sketchy and in Anki the <img> can report complete before naturalWidth is set).
  function watch(selector, fn){
    document.querySelectorAll(selector).forEach(function(box){
      var img = box.querySelector('img');
      if (!img) return;
      var done = false;
      function ready(){ return img.naturalWidth && box.clientWidth && box.clientHeight; }
      function run(){ if (ready()){ done = true; fn(box); } }

      clearArrow(box);                                 // never leave a stale arrow over a blank frame
      if (ready()) { run(); }
      img.addEventListener('load', function(){ run(); });   // redraw whenever the image (re)loads
      img.addEventListener('error', function(){ clearArrow(box); });

      // Poll for up to ~10s in case 'load' already fired or dimensions lag behind it.
      var tries = 0;
      var poll = setInterval(function(){
        if (done || tries++ > 100) { clearInterval(poll); return; }
        run();
      }, 100);
    });

    // Re-layout on resize so a card first shown at one size (preview) and then another
    // (review, or a rotated phone) keeps the arrow on the symbol instead of drifting.
    var rz;
    window.addEventListener('resize', function(){
      clearTimeout(rz);
      rz = setTimeout(function(){
        document.querySelectorAll(selector).forEach(fn);
      }, 150);
    });
  }

  watch('.crop', layoutCrop);
  watch('.sketch', layoutSketch);
})();
