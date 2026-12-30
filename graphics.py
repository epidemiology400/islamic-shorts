#!/usr/bin/env python3
"""مشاهد الرسوم المتحركة الأصلية لـ «أثرٌ يبقى» (بطلب المستخدم 2026-12-29).

تصميم خاص بالقناة (لا نسخ لأعمال غيرنا): خلفية مرسومة هادئة (سماء متدرجة، شمس، غيوم، أفق بقباب
ومآذن عامة، ماء)، ورمز محوري يتحرك مع المعنى (ميزان، نخلة، كنز، خطوات، عدّاد، أيقونة)، بلا شخصيات.
يُرسم كل مشهد صفحةَ HTML/SVG، ويُصوَّر إطاراً إطاراً بـ Playwright (Chromium المثبّت) إلى MP4،
فيُحفظ في clips/<id>.mp4 بترخيص own، ويعامله render كأي مقطع مرفوع يدوياً (بلا تدرج ولا حبيبات).

مواصفة المشهد في episode.json (داخل shot):
  "graphic": {
    "scene": "mizan" | "palm" | "chest" | "steps" | "counter" | "icon" | "plain",
    "palette": "dawn" | "day" | "night",          (افتراضي dawn)
    "keyword": "ثلاث خطوات",                       (اختياري: كلمة ذهبية كبيرة أعلى المشهد)
    ... معاملات المشهد (انظر SCENES في الأسفل وREADME)
  }
"""
import json
import subprocess
from pathlib import Path

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).resolve().parent

PALETTES = {
    "dawn": {"sky": ["#EFC3C6", "#F6D3C4", "#FBE6CF"], "sun": "#FFF1D6", "water": ["#B8BFD8", "#8F9CC0"],
             "skyline": "#C9A9B8", "cloud": "#FFF6F0", "ink": "#5A3E4E"},
    "day": {"sky": ["#B9D6EC", "#D6E6F0", "#F4EBDD"], "sun": "#FFF8E6", "water": ["#9EC3D9", "#6F9DBD"],
            "skyline": "#A9BFCF", "cloud": "#FFFFFF", "ink": "#2F4A5E"},
    "night": {"sky": ["#18213D", "#2A3260", "#55507A"], "sun": "#F4EBC8", "water": ["#2B3458", "#1B2240"],
              "skyline": "#3A3D66", "cloud": "#4A4F7C", "ink": "#E9E2CF"},
}

PAGE = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:Tajawal;src:url('file://__FONTS__/Tajawal-Bold.ttf');font-weight:700}
@font-face{font-family:Amiri;src:url('file://__FONTS__/Amiri-Bold.ttf');font-weight:700}
html,body{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000}
svg{display:block}
text{font-family:Tajawal;font-weight:700}
.kw{font-family:Amiri;font-weight:700}
</style></head><body>
<svg id="s" width="1080" height="1920" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
<defs>
 <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="__SKY0__"/><stop offset=".55" stop-color="__SKY1__"/><stop offset="1" stop-color="__SKY2__"/></linearGradient>
 <linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="__W0__"/><stop offset="1" stop-color="__W1__"/></linearGradient>
 <radialGradient id="sunG"><stop offset="0" stop-color="__SUN__" stop-opacity="1"/><stop offset=".55" stop-color="__SUN__" stop-opacity=".55"/><stop offset="1" stop-color="__SUN__" stop-opacity="0"/></radialGradient>
 <linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F3D98B"/><stop offset=".5" stop-color="#D4A64A"/><stop offset="1" stop-color="#A9782A"/></linearGradient>
 <linearGradient id="wood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#B4733A"/><stop offset="1" stop-color="#7A4A22"/></linearGradient>
 <radialGradient id="glow"><stop offset="0" stop-color="#FFF4C8" stop-opacity=".95"/><stop offset="1" stop-color="#FFF4C8" stop-opacity="0"/></radialGradient>
 <linearGradient id="band" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B1530" stop-opacity="0"/><stop offset=".3" stop-color="#1B1530" stop-opacity=".28"/><stop offset=".7" stop-color="#1B1530" stop-opacity=".28"/><stop offset="1" stop-color="#1B1530" stop-opacity="0"/></linearGradient>
 <filter id="soft"><feGaussianBlur stdDeviation="6"/></filter>
 <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#3B2A1A" flood-opacity=".28"/></filter>
</defs>
<rect width="1080" height="1920" fill="url(#sky)"/>
<circle id="sun" cx="760" cy="1180" r="230" fill="url(#sunG)"/>
<g id="clouds" fill="__CLOUD__" opacity=".85"></g>
<g id="stars" fill="#FFF7DA"></g>
<g id="skyline" fill="__SKYLINE__" opacity=".75"></g>
<rect y="1395" width="1080" height="525" fill="url(#water)"/>
<g id="waves" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="3" fill="none"></g>
<rect y="1385" width="1080" height="16" fill="#EAD9C0" opacity=".9"/>
<g id="frame" fill="none" stroke="#D4A64A" stroke-opacity=".7" stroke-width="2.5"></g>
<g id="stage"></g>
<rect y="1090" width="1080" height="400" fill="url(#band)" id="band"/>
<g id="top"></g>
</svg>
<script>
const P = __PARAMS__;
const NS = "http://www.w3.org/2000/svg";
const $ = id => document.getElementById(id);
function el(tag, attrs, parent, text){ const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]); if (text !== undefined) e.textContent = text;
  if (parent) parent.appendChild(e); return e; }
const clamp = x => x < 0 ? 0 : x > 1 ? 1 : x;
const ease = x => { x = clamp(x); return (1 - Math.cos(Math.PI * x)) / 2; };
// منحنى بيزييه مكعّب مثل CSS cubic-bezier (فكرة مكتبة bezier-easing، تنفيذ مستقل): حركة تبدأ سريعة وتهدأ بنعومة
const bez = (x1, y1, x2, y2) => { const A = (a, b) => 1 - 3 * b + 3 * a, B = (a, b) => 3 * b - 6 * a, C = a => 3 * a;
  const f = (t, a, b) => ((A(a, b) * t + B(a, b)) * t + C(a)) * t, df = (t, a, b) => 3 * A(a, b) * t * t + 2 * B(a, b) * t + C(a);
  return x => { x = clamp(x); if (x === 0 || x === 1) return x; let t = x;
    for (let i = 0; i < 8; i++) { const d = df(t, x1, x2); if (Math.abs(d) < 1e-6) break; t -= (f(t, x1, x2) - x) / d; }
    t = clamp(t); return f(t, y1, y2); }; };
const easeOut = bez(0.16, 1, 0.3, 1);     // دخول العناصر وصعود العدّاد: سريع ثم يهدأ (expo-out)
const easeStd = bez(0.4, 0, 0.2, 1);      // حركة عنصر ظاهر من موضع إلى آخر (standard)
const back = x => { x = clamp(x); const c = 1.6; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const AR = n => String(n).replace(/[0-9]/g, d => "٠١٢٣٤٥٦٧٨٩"[d]);
const D = P._dur;

// ---------- الخلفية الثابتة
(function bg(){
  const sl = $("skyline");
  // قباب ومآذن عامة بعيدة (ليست مبنى بعينه)
  const parts = [[90,70,40],[230,0,0],[300,95,52],[470,0,0],[640,60,36],[800,110,60],[960,0,0]];
  el("rect", {x:0, y:1340, width:1080, height:60}, sl);
  parts.forEach(([x, h, r]) => { if (r) { el("circle", {cx:x, cy:1342 - h + r, r:r}, sl);
      el("rect", {x:x - r, y:1342 - h + r, width:2 * r, height:h - r + 2}, sl); } });
  [[180,170],[520,205],[900,160]].forEach(([x, h]) => { el("rect", {x:x - 9, y:1342 - h, width:18, height:h}, sl);
      el("polygon", {points:`${x-13},${1342-h} ${x+13},${1342-h} ${x},${1342-h-34}`}, sl);
      el("rect", {x:x - 14, y:1342 - h + 40, width:28, height:8}, sl); });
  const fr = $("frame");
  el("rect", {x:26, y:26, width:1028, height:1868, rx:4}, fr);
  el("rect", {x:38, y:38, width:1004, height:1844, rx:4, "stroke-opacity":".35"}, fr);
  if (P.palette === "night") for (let i = 0; i < 70; i++) {
    const r1 = Math.abs(Math.sin(i * 12.9898) * 43758.5453) % 1, r2 = Math.abs(Math.sin(i * 78.233) * 12345.678) % 1;
    const x = 40 + r1 * 1000, y = 60 + r2 * 1150; el("circle", {cx:x, cy:y, r:(i % 3) + 1.2, class:"st", "data-k":i}, $("stars")); }
  else $("sun").setAttribute("cy", 1150);
})();

function clouds(t){ const g = $("clouds"); g.innerHTML = "";
  [[120,300,1.0],[760,420,0.8],[420,980,1.2],[880,1060,0.7]].forEach(([x, y, s], i) => {
    const dx = ((x + t * (8 + 4 * i)) % 1300) - 110; const c = el("g", {transform:`translate(${dx},${y}) scale(${s})`}, g);
    el("ellipse", {cx:0, cy:0, rx:120, ry:34}, c); el("ellipse", {cx:-50, cy:-22, rx:60, ry:36}, c); el("ellipse", {cx:40, cy:-30, rx:70, ry:44}, c); }); }
function waves(t){ const g = $("waves"); g.innerHTML = "";
  for (let r = 0; r < 6; r++) { const y = 1450 + r * 78; let d = "";
    for (let x = -60; x <= 1140; x += 30) { const yy = y + Math.sin((x / 70) + t * 1.4 + r) * 6; d += (x === -60 ? "M" : "L") + x + "," + yy.toFixed(1); }
    el("path", {d:d, "stroke-opacity":(0.35 - r * 0.04).toFixed(2)}, g); } }
function twinkle(t){ document.querySelectorAll(".st").forEach(s => { const k = +s.dataset.k;
  s.setAttribute("opacity", (0.45 + 0.55 * Math.abs(Math.sin(t * 1.3 + k))).toFixed(2)); }); }

// ---------- عناصر مشتركة
function medal(g, x, y, r, color, k){ // وسام بإطار نجمة ثمانية
  const m = el("g", {transform:`translate(${x},${y}) scale(${k})`}, g);
  el("rect", {x:-r, y:-r, width:2*r, height:2*r, fill:"url(#gold)", filter:"url(#shadow)"}, m);
  el("rect", {x:-r, y:-r, width:2*r, height:2*r, fill:"url(#gold)", transform:"rotate(45)"}, m);
  el("circle", {r:r * 0.9, fill:color, stroke:"#F3D98B", "stroke-width":5}, m);
  return m; }
function pillW(text, size){ return Math.max(160, text.length * size * 0.5 + 64); }
function pill(g, x, y, text, color, k, size, anchorEnd){ size = size || 44;
  const w = pillW(text, size); if (anchorEnd) x = x - w / 2;
  const p = el("g", {transform:`translate(${x},${y}) scale(${k})`, opacity:Math.min(1, k)}, g);
  el("rect", {x:-w / 2, y:-size * 0.85, width:w, height:size * 1.7, rx:size * 0.85, fill:color, stroke:"#F3D98B", "stroke-width":3, filter:"url(#shadow)"}, p);
  el("text", {x:0, y:size * 0.34, "text-anchor":"middle", "font-size":size, fill:"#FFF8E8", direction:"rtl"}, p, text);
  return p; }
const ICONS = {
  book:  g => { el("path", {d:"M-62,-38 Q-30,-52 0,-36 Q30,-52 62,-38 L62,44 Q30,30 0,46 Q-30,30 -62,44 Z", fill:"#FFF8E8"}, g);
                el("path", {d:"M0,-36 L0,46", stroke:"#C9A15A", "stroke-width":4}, g); },
  drop:  g => el("path", {d:"M0,-62 C30,-20 48,6 48,26 A48,48 0 0 1 -48,26 C-48,6 -30,-20 0,-62 Z", fill:"#FFF8E8"}, g),
  sun:   g => { el("circle", {r:30, fill:"#FFF8E8"}, g); for (let i = 0; i < 8; i++) el("rect", {x:-5, y:-62, width:10, height:20, rx:5, fill:"#FFF8E8", transform:`rotate(${i*45})`}, g); },
  moon:  g => el("path", {d:"M18,-56 A60,60 0 1 0 18,56 A46,46 0 1 1 18,-56 Z", fill:"#FFF8E8"}, g),
  heart: g => el("path", {d:"M0,48 C-70,0 -60,-56 -22,-56 C-8,-56 0,-44 0,-36 C0,-44 8,-56 22,-56 C60,-56 70,0 0,48 Z", fill:"#FFF8E8"}, g),
  star:  g => el("polygon", {points:"0,-60 17,-20 60,-18 26,10 38,54 0,30 -38,54 -26,10 -60,-18 -17,-20", fill:"#FFF8E8"}, g),
  house: g => { el("polygon", {points:"-58,-6 0,-58 58,-6", fill:"#FFF8E8"}, g); el("rect", {x:-42, y:-8, width:84, height:62, fill:"#FFF8E8"}, g);
                el("rect", {x:-12, y:20, width:24, height:34, fill:"#8C6A3A"}, g); },
  scale: g => { el("rect", {x:-4, y:-46, width:8, height:92, fill:"#FFF8E8"}, g); el("rect", {x:-56, y:-44, width:112, height:8, rx:4, fill:"#FFF8E8"}, g);
                el("path", {d:"M-70,4 L-42,4 L-56,-36 Z M42,4 L70,4 L56,-36 Z", fill:"none", stroke:"#FFF8E8", "stroke-width":5}, g);
                el("rect", {x:-30, y:44, width:60, height:8, rx:4, fill:"#FFF8E8"}, g); },
  check: g => el("path", {d:"M-44,0 L-12,32 L48,-34", fill:"none", stroke:"#FFF8E8", "stroke-width":16, "stroke-linecap":"round", "stroke-linejoin":"round"}, g),
  quote: g => { el("text", {x:0, y:40, "text-anchor":"middle", "font-size":130, fill:"#FFF8E8", class:"kw"}, g, "«»"); },
};
const COLORS = ["#2E6B5E", "#3B4F86", "#8A2F45", "#6A4A8C", "#2F6E8E"];
function keyword(top, t){ if (!P.keyword) return;
  const k = back((t - 0.15) / 0.6); const y = P.keyword_y || 420;
  const g = el("g", {transform:`translate(540,${y}) scale(${0.7 + 0.3 * k})`, opacity:clamp((t - 0.1) / 0.35)}, top);
  el("text", {x:0, y:0, "text-anchor":"middle", "font-size":P.keyword_size || 132, fill:"url(#gold)", class:"kw", stroke:"#7A5420", "stroke-width":1.5, filter:"url(#shadow)", direction:"rtl"}, g, P.keyword);
  const w = Math.min(820, P.keyword.length * 62 * easeOut((t - 0.4) / 0.7));
  el("path", {d:`M${-w/2},44 Q0,${64} ${w/2},44`, stroke:"#D4A64A", "stroke-width":4, fill:"none"}, g); }

// ---------- المشاهد
const SCENES = {
  plain(st, t){},
  mizan(st, t){  // ميزان يميل نحو الكفة الأثقل: tilt بالدرجات (موجب = الكفة اليمنى أثقل)، left/right: محتوى الكفتين
    const cx = 540, cy = P.y || 700, L = 330, ch = 200;
    const a = (P.tilt_from || 0) + ((P.tilt || 0) - (P.tilt_from || 0)) * back((t - (P.at || 0.5)) / 1.1);
    const sway = Math.sin(t * 1.6) * 0.6; const ang = (a + sway) * Math.PI / 180;
    const g = el("g", {filter:"url(#shadow)"}, st);
    el("rect", {x:cx - 14, y:cy, width:28, height:330, fill:"url(#gold)"}, g);
    el("path", {d:`M${cx-130},${cy+360} Q${cx},${cy+300} ${cx+130},${cy+360} Z`, fill:"url(#gold)"}, g);
    el("rect", {x:cx - 150, y:cy + 356, width:300, height:22, rx:11, fill:"#A9782A"}, g);
    const ex = L * Math.cos(ang), ey = L * Math.sin(ang);
    [[-1, "left"], [1, "right"]].forEach(([sgn, side]) => {
      const hx = cx + sgn * ex, hy = cy + sgn * ey; const px = hx, py = hy + ch;
      el("path", {d:`M${hx},${hy} L${px-95},${py} M${hx},${hy} L${px+95},${py}`, stroke:"#C9A15A", "stroke-width":3}, g);
      content(g, px, py - 6, P[side], t);
      el("path", {d:`M${px-115},${py} Q${px},${py+70} ${px+115},${py} Z`, fill:"url(#gold)"}, g); });
    el("rect", {x:cx - L - 10, y:cy - 11, width:2 * L + 20, height:22, rx:11, fill:"url(#gold)", transform:`rotate(${a + sway} ${cx} ${cy})`}, g);
    el("circle", {cx:cx, cy:cy, r:26, fill:"#2E6B5E", stroke:"#F3D98B", "stroke-width":6}, g); },
  palm(st, t){   // نخلة تنمو من الأرض: count نخلات، grow مدة النمو
    const n = P.count || 1; const base = P.y || 1110;
    for (let i = 0; i < n; i++) {
      const x = n === 1 ? 540 : 200 + i * (680 / (n - 1)); const s = (n === 1 ? 0.88 : 0.58) * back((t - 0.3 - i * 0.35) / (P.grow || 1.4));
      if (s <= 0) continue; const g = el("g", {transform:`translate(${x},${base}) scale(${s})`, filter:"url(#shadow)"}, st);
      el("ellipse", {cx:0, cy:6, rx:150, ry:26, fill:"#6E8F4E"}, g);
      for (let k = 0; k < 9; k++) el("path", {d:`M${-16 + k},${-k * 49} l${32 - 2 * k},0 l${-2},${-50} l${-28 + 2 * k},0 Z`, fill: k % 2 ? "#8A5A2E" : "#9C6B38"}, g);
      const top = -440; const sw = Math.sin(t * 1.2 + i) * 3;
      for (let f = 0; f < 9; f++) { const ang = -170 + f * 20 + sw;
        el("path", {d:"M0,0 C60,-40 170,-30 250,40 C170,0 80,-6 0,10 Z", fill: f % 2 ? "#3F7A4A" : "#4E8F55", transform:`translate(0,${top}) rotate(${ang})`}, g); }
      [[-40, top + 40], [36, top + 46], [0, top + 60]].forEach(([dx, dy]) => { for (let d = 0; d < 7; d++)
        el("circle", {cx:dx + (d % 3 - 1) * 12, cy:dy + Math.floor(d / 3) * 12, r:8, fill:"#E08A2E"}, g); }); } },
  chest(st, t){  // صندوق كنز يُفتح فيخرج النور: open وقت الفتح
    const cx = 540, cy = P.y || 860; const o = easeStd((t - (P.open || 0.8)) / 0.8);
    const g = el("g", {filter:"url(#shadow)"}, st);
    if (o > 0) { el("circle", {cx:cx, cy:cy - 40, r:300 * o, fill:"url(#glow)"}, g);
      for (let i = 0; i < 9; i++) el("rect", {x:cx - 6, y:cy - 420 * o, width:12, height:320 * o, rx:6, fill:"#FFF1B8", opacity:.55, transform:`rotate(${-60 + i * 15} ${cx} ${cy - 40})`}, g); }
    el("rect", {x:cx - 190, y:cy - 40, width:380, height:210, rx:18, fill:"url(#wood)"}, g);
    [-120, 120].forEach(dx => el("rect", {x:cx + dx - 14, y:cy - 40, width:28, height:210, fill:"url(#gold)"}, g));
    el("rect", {x:cx - 190, y:cy + 60, width:380, height:16, fill:"url(#gold)"}, g);
    const lid = el("g", {transform:`rotate(${-62 * o} ${cx - 190} ${cy - 40})`}, g);
    el("path", {d:`M${cx-190},${cy-40} L${cx-190},${cy-110} Q${cx},${cy-200} ${cx+190},${cy-110} L${cx+190},${cy-40} Z`, fill:"url(#wood)"}, lid);
    [-120, 120].forEach(dx => el("rect", {x:cx + dx - 14, y:cy - 160, width:28, height:120, fill:"url(#gold)"}, lid));
    el("rect", {x:cx - 26, y:cy - 70, width:52, height:62, rx:10, fill:"url(#gold)"}, o > 0.05 ? g : lid);
    if (o > 0.3) for (let i = 0; i < 7; i++) el("polygon", {points:"0,-18 14,0 0,18 -14,0", fill:["#7FD0E6","#E66A8A","#F3D98B","#8BD18B"][i % 4],
        transform:`translate(${cx - 120 + i * 40},${cy - 50 - Math.abs(Math.sin(t * 2 + i)) * 20 * o})`}, g); },
  steps(st, t){  // سلسلة خطوات تظهر تباعاً: items [{label, icon}], times [ث من بداية المشهد]
    const it = P.items || []; const n = it.length; const y0 = P.y || 440, gap = P.gap || Math.min(180, 380 / Math.max(1, n - 1));
    const times = P.times || it.map((_, i) => 0.3 + i * (D * 0.7) / Math.max(1, n));
    const xs = 850; for (let i = 0; i < n; i++) {
      const k = back((t - times[i]) / 0.55); if (k <= 0) continue; const y = y0 + i * gap;
      if (i) el("path", {d:`M${xs},${y - gap + 70} L${xs},${y - 70}`, stroke:"#C9A15A", "stroke-width":5, "stroke-dasharray":"4 12", "stroke-linecap":"round", opacity:k}, st);
      const active = (P.active === undefined) ? (i === n - 1 || t < (times[i + 1] || 1e9)) : P.active === i;
      const m = medal(st, xs, y, 64, COLORS[i % COLORS.length], k * (active ? 1.06 : 0.92));
      if (it[i].icon && ICONS[it[i].icon]) { const ic = el("g", {transform:"scale(.62)"}, m); ICONS[it[i].icon](ic); }
      else el("text", {x:0, y:24, "text-anchor":"middle", "font-size":70, fill:"#FFF8E8"}, m, AR(i + 1));
      const sz = pillW(it[i].label, 50) > 700 ? 40 : 50;
      pill(st, xs - 100, y, it[i].label, active ? COLORS[i % COLORS.length] : "#7D6A5E", Math.min(1, k), sz, true); } },
  counter(st, t){ // عدّاد ذهبي يصعد إلى value خلال count ث، وتحته label
    const cx = 540, cy = P.y || 740, R = 190; const p = easeOut((t - 0.3) / (P.count || 1.6));  // يتباطأ قرب الرقم الأخير كعدّادات الإحصاءات
    const v = Math.round((P.from || 0) + ((P.value || 100) - (P.from || 0)) * p);
    const g = el("g", {filter:"url(#shadow)"}, st);
    el("circle", {cx:cx, cy:cy, r:R + 26, fill:"#2E6B5E"}, g);
    el("circle", {cx:cx, cy:cy, r:R, fill:"none", stroke:"#F3D98B", "stroke-opacity":.3, "stroke-width":22}, g);
    const C = 2 * Math.PI * R; el("circle", {cx:cx, cy:cy, r:R, fill:"none", stroke:"url(#gold)", "stroke-width":22, "stroke-linecap":"round",
        "stroke-dasharray":`${C * p} ${C}`, transform:`rotate(-90 ${cx} ${cy})`}, g);
    el("text", {x:cx, y:cy + 62, "text-anchor":"middle", "font-size":P.value >= 1000 ? 130 : 170, fill:"#FFF3D0"}, g, AR(v) + (P.suffix || ""));
    if (P.label) pill(st, cx, cy + R + 100, P.label, "#8A2F45", back((t - 0.9) / 0.5), 50); },
  icon(st, t){   // أيقونة كبيرة في وسام: icon من ICONS، label تحته
    const k = back((t - 0.2) / 0.6); const y = P.y || 760;
    if (P.halo !== false) el("circle", {cx:540, cy:y, r:260 * k, fill:"url(#glow)", opacity:.8}, st);
    const m = medal(st, 540, y + Math.sin(t * 1.5) * 6, 150, P.color || "#2E6B5E", k);
    const ic = el("g", {transform:"scale(1.6)"}, m); (ICONS[P.icon] || ICONS.star)(ic);
    if (P.label) pill(st, 540, y + 270, P.label, P.color || "#2E6B5E", back((t - 0.6) / 0.5), 54); },
};
function content(g, x, y, kind, t){
  if (!kind) return; const c = el("g", {}, g);
  if (kind === "gems") ["#7FD0E6", "#E66A8A", "#8BD18B", "#F3D98B", "#B59BEB"].forEach((col, i) =>
      el("polygon", {points:"0,-30 22,0 0,30 -22,0", fill:col, stroke:"#FFFFFF", "stroke-width":2, transform:`translate(${x - 60 + i * 30},${y - 24 - (i % 2) * 26})`}, c));
  if (kind === "pearls") for (let i = 0; i < 12; i++) el("circle", {cx:x - 66 + (i % 6) * 26, cy:y - 16 - Math.floor(i / 6) * 24, r:12, fill:"#FBF6EE", stroke:"#D9CFC2"}, c);
  if (kind === "feather") el("path", {d:`M${x-50},${y-8} C${x-10},${y-70} ${x+40},${y-60} ${x+60},${y-40} C${x+20},${y-30} ${x-20},${y-20} ${x-50},${y-8} Z`, fill:"#FFFFFF", stroke:"#D9CFC2"}, c);
  if (kind === "gold") for (let i = 0; i < 3; i++) el("rect", {x:x - 70 + i * 48, y:y - 34, width:44, height:28, rx:4, fill:"url(#gold)", stroke:"#8C6A2A"}, c);
  if (kind === "heart") { const h = el("g", {transform:`translate(${x},${y - 46}) scale(.75)`}, c); ICONS.heart(h); h.firstChild.setAttribute("fill", "#E66A8A"); }
}

function render(t){
  clouds(t); waves(t); twinkle(t);
  const st = $("stage"); st.innerHTML = ""; const top = $("top"); top.innerHTML = "";
  // للصور الثابتة: تصغير الرمز المحوري وإزاحته (stage_scale، stage_dy) ليتسع النص
  const sc = P.stage_scale || 1, dy = P.stage_dy || 0;
  st.setAttribute("transform", `translate(${540 * (1 - sc)},${760 * (1 - sc) + dy}) scale(${sc})`);
  (SCENES[P.scene] || SCENES.plain)(st, t);
  keyword(top, t);
  $("band").setAttribute("opacity", P.band === false ? 0 : 1);
}
window.render = render;
</script></body></html>"""


def build_page(spec, dur):
    pal = PALETTES.get(spec.get("palette", "dawn"), PALETTES["dawn"])
    params = {**spec, "_dur": dur, "palette": spec.get("palette", "dawn")}
    html = (PAGE.replace("__FONTS__", str(ROOT / "fonts"))
            .replace("__SKY0__", pal["sky"][0]).replace("__SKY1__", pal["sky"][1]).replace("__SKY2__", pal["sky"][2])
            .replace("__W0__", pal["water"][0]).replace("__W1__", pal["water"][1]).replace("__SUN__", pal["sun"])
            .replace("__CLOUD__", pal["cloud"]).replace("__SKYLINE__", pal["skyline"])
            .replace("__PARAMS__", json.dumps(params, ensure_ascii=False)))
    return html


def render_clip(spec, dur, out_path, work_dir):
    """يصوّر مشهداً واحداً مدته dur ثانية إلى out_path (H.264، 1080×1920، 30 إطاراً/ث)."""
    from playwright.sync_api import sync_playwright
    work_dir.mkdir(parents=True, exist_ok=True)
    page_file = work_dir / (out_path.stem + ".html")
    page_file.write_text(build_page(spec, dur), encoding="utf-8")
    n = int(round(dur * FPS))
    ff = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                           "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                           "-pix_fmt", "yuv420p", "-r", str(FPS), str(out_path)], stdin=subprocess.PIPE)
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.goto(page_file.as_uri())
        pg.wait_for_timeout(250)
        for i in range(n):
            pg.evaluate(f"render({i / FPS:.4f})")
            ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
        br.close()
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("فشل ترميز مشهد الرسوم " + out_path.name)
    return out_path


def still(spec, t, dur, out_png, work_dir):
    """إطار واحد للمعاينة السريعة."""
    from playwright.sync_api import sync_playwright
    work_dir.mkdir(parents=True, exist_ok=True)
    page_file = work_dir / (Path(out_png).stem + ".html")
    page_file.write_text(build_page(spec, dur), encoding="utf-8")
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        pg.goto(page_file.as_uri())
        pg.wait_for_timeout(250)
        pg.evaluate(f"render({t})")
        pg.screenshot(path=str(out_png))
        br.close()
