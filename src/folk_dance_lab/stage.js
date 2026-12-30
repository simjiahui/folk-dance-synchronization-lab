// Shared by player.html, circle.html and game.html: the live model, sound and drawing helpers.
// Each page defines C (colors), N (dancers) and the #volume control first.
const $ = id => document.getElementById(id);
const canvas = $("stage"), g = canvas.getContext("2d"), TAU = 2 * Math.PI;
const color = i => `hsl(${(i * 360 / N + 20) % 360} 62% ${C.dark ? 64 : 45}%)`;
let audio = null, bus = null;
document.documentElement.style.colorScheme = C.dark ? "dark" : "light";
document.body.style.background = C.bg;
document.body.style.color = C.text;

function tone(at, type, from, to, length, loud) {
  const o = audio.createOscillator(), v = audio.createGain();
  o.type = type;
  o.frequency.setValueAtTime(from, at);
  o.frequency.exponentialRampToValueAtTime(to, at + length);
  v.gain.setValueAtTime(0.0001, at);
  v.gain.exponentialRampToValueAtTime(Math.max(0.0002, loud), at + 0.006);
  v.gain.exponentialRampToValueAtTime(0.0001, at + length);
  o.connect(v).connect(bus);
  o.start(at); o.stop(at + length + 0.02);
}
function instrument(e, at) {
  if (e.kind === "stamp") {
    const pitch = 190 * Math.pow(2, [0, 3, 5, 7, 10][e.value % 5] / 12);
    tone(at, "triangle", pitch * 1.6, pitch, 0.09, 0.75 / Math.sqrt(N));
    return;
  }
  if (e.loud <= 0) return;
  if (e.kind === "drum") tone(at, "sine", e.value ? 150 : 115, e.value ? 80 : 50, 0.28, 0.5 * Math.min(1.3, e.loud));
  if (e.kind === "tick") tone(at, "square", 2100, 1500, 0.025, 0.025);
  if (e.kind === "tune") {
    const f = 440 * Math.pow(2, (e.value - 69) / 12);
    tone(at, "triangle", f, f, 0.42, 0.15);
    tone(at, "sawtooth", f * 1.003, f * 1.003, 0.2, 0.022);
  }
}
function newBus() {
  if (bus) bus.disconnect();   // Drops anything already scheduled.
  bus = audio.createGain();
  bus.gain.value = Number($("volume").value);
  const limiter = audio.createDynamicsCompressor();
  bus.connect(limiter).connect(audio.destination);
}

function dancer(x, y, size, i, phase, landed) {
  // One hop per cycle: feet touch the ground when the phase completes a full turn.
  const hop = Math.abs(Math.sin(phase / 2)), sway = Math.sin(phase) * size * 0.1;
  const squash = landed < 0.16 ? 1 - landed / 0.16 : 0;
  const foot = y - hop * size * 0.42, hip = foot - size * (0.42 - 0.08 * squash);
  const neck = hip - size * 0.42, head = neck - size * 0.17, bend = hop * size * 0.16;
  g.fillStyle = C.dark ? "rgba(0,0,0,.35)" : "rgba(40,60,60,.15)";
  g.beginPath(); g.ellipse(x, y + 2, size * (0.3 - hop * 0.1), size * 0.08, 0, 0, TAU); g.fill();
  if (landed < 0.45) {
    const s = landed / 0.45;
    g.strokeStyle = color(i); g.globalAlpha = 1 - s; g.lineWidth = 3;
    g.beginPath(); g.ellipse(x, y + 2, size * (0.3 + 0.5 * s), size * (0.09 + 0.15 * s), 0, 0, TAU);
    g.stroke(); g.globalAlpha = 1;
  }
  g.strokeStyle = g.fillStyle = color(i);
  g.lineCap = g.lineJoin = "round"; g.lineWidth = size * 0.1;
  g.beginPath();
  g.moveTo(x - size * 0.13, foot); g.lineTo(x - size * 0.12 - bend * 0.3, (foot + hip) / 2); g.lineTo(x + sway * 0.5, hip);
  g.lineTo(x + size * 0.12 + bend, (foot + hip) / 2); g.lineTo(x + size * 0.13, foot - bend * 0.8);
  g.stroke();
  g.lineWidth = size * 0.2;
  g.beginPath(); g.moveTo(x + sway * 0.5, hip); g.lineTo(x + sway, neck + size * 0.06); g.stroke();
  g.beginPath(); g.arc(x + sway, head, size * 0.14, 0, TAU); g.fill();
  g.fillStyle = C.bg; g.font = `700 ${Math.round(size * 0.17)}px system-ui`;
  g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(i + 1, x + sway, head + 1);
  return {x: x + sway, y: neck + size * 0.12};
}
function text(s, x, y, size, fill, align = "left", weight = 400) {
  g.fillStyle = fill; g.font = `${weight} ${size}px "Source Sans Pro", system-ui, sans-serif`;
  g.textAlign = align; g.textBaseline = "alphabetic"; g.fillText(s, x, y);
}

// ---- The model, for pages where the visitor dances -----------------------------------
// theta[0] is you. me is your phase, or null while you hold nobody's hands. Everyone else has
// natural pace W and is pulled by their neighbours with strength K and by the music with F.
function rates(theta, me, K, F, beat, W) {
  return theta.map((x, i) => {
    if (i === 0) return 0;
    let pull = 0;
    for (const j of [i - 1, (i + 1) % N])
      if (j !== 0) pull += Math.sin(theta[j] - x);
      else if (me !== null) pull += Math.sin(me - x);
    return W + K * pull + F * Math.sin(beat - x);
  });
}
// Heun's method in steps of at most 5 ms; phase and beat give values at a time.
// beat may be null when F is 0.
function advance(theta, t, dt, phase, K, F, beat, W) {
  const steps = Math.ceil(dt / 0.005), h = dt / steps, music = beat || (() => 0);
  for (let k = 0; k < steps; k++, t += h) {
    const a = rates(theta, phase(t), K, F, music(t), W);
    const b = rates(theta.map((x, i) => x + h * a[i]), phase(t + h), K, F, music(t + h), W);
    theta = theta.map((x, i) => x + h * (a[i] + b[i]) / 2);
  }
  return theta;
}
