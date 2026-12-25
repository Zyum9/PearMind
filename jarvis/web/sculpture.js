/* PearMind — скульптура на главном экране.
   Одна форма, разные материалы. Чистый WebGL2, без библиотек: сетки считаются при запуске,
   студийный свет задан формулами, поэтому картинок и HDR-карт не нужно. */
const V = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  norm: a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
};
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
const smax = (a, b, k) => -smin(-a, -b, k);
const lin = h => [1, 3, 5].map(i => Math.pow(parseInt(h.slice(i, i + 2), 16) / 255, 2.2));
const mixA = (a, b, t) => a.map((x, i) => x + (b[i] - x) * t);
const FLOOR = -.985;

/* ---------- форма груши: одна функция в JS (сетка) и в GLSL (луч внутри стекла) ---------- */
const SHAPE = `
uniform int uShape;
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float smax(float a,float b,float k){return -smin(-a,-b,k);}
vec3 bend(vec3 p){float t=smoothstep(-.35,1.05,p.y);return vec3(p.x-.17*t*t,p.y,p.z-.04*t);}
float sd(vec3 q){
  if(uShape==1)return length(q-vec3(0.,-.16,0.))-.70;
  if(uShape==2)return length(q-vec3(0.,-.10,0.))-.36;
  vec3 p=bend(q);float r=length(p.xz);
  float d=smin(length(vec2(r,(p.y+.38)*1.02))-.625,length(vec2(r,(p.y-.46)*.90))-.215,.60);
  d=smax(d,-(length(vec2(r,p.y-.90))-.15),.13);
  d=smax(d,-(length(vec2(r,p.y+1.13))-.18),.16);
  return d*.92;
}
vec3 grad(vec3 p){const vec2 e=vec2(.004,-.004);return normalize(e.xyy*sd(p+e.xyy)+e.yyx*sd(p+e.yyx)+e.yxy*sd(p+e.yxy)+e.xxx*sd(p+e.xxx));}`;
function sd2(r, y) {
  let d = smin(Math.hypot(r, (y + .38) * 1.02) - .625, Math.hypot(r, (y - .46) * .90) - .215, .60);
  d = smax(d, -(Math.hypot(r, y - .90) - .15), .13);
  return smax(d, -(Math.hypot(r, y + 1.13) - .18), .16);
}
const bendAt = y => { const t = smooth(-.35, 1.05, y); return [.17 * t * t, .04 * t]; };
const sd3 = p => { const b = bendAt(p[1]); return sd2(Math.hypot(p[0] - b[0], p[2] - b[1]), p[1]); };

function contour(step = .0125) {              // обход профиля снизу вверх с шагом вдоль линии
  let y = -1.4; while (sd2(0, y) > 0) y += .0005;
  const pts = [[0, y]]; let r = 0, dir = [1, 0];
  const g = (r, y) => { const e = 1e-4; return [(sd2(r + e, y) - sd2(Math.abs(r - e), y)) / (2 * e), (sd2(r, y + e) - sd2(r, y - e)) / (2 * e)]; };
  for (let i = 0; i < 1200; i++) {
    let nr = r + dir[0] * step, ny = y + dir[1] * step;
    for (let k = 0; k < 4; k++) { const d = sd2(Math.abs(nr), ny), q = g(Math.abs(nr), ny), l = q[0] * q[0] + q[1] * q[1] || 1; nr -= d * q[0] / l; ny -= d * q[1] / l; }
    if (nr <= 0 && i > 5) { pts.push([0, ny]); break; }
    dir = [nr - r, ny - y]; const l = Math.hypot(dir[0], dir[1]); dir = [dir[0] / l, dir[1] / l];
    r = nr; y = ny; pts.push([r, y]);
  }
  return pts;
}
const grid = (I, rows, cols, flip) => { for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) { const a = i * (cols + 1) + j, b = a + cols + 1; flip ? I.push(a, a + 1, b, a + 1, b + 1, b) : I.push(a, b, a + 1, a + 1, b, b + 1); } };

function pearMesh(seg = 128) {
  const c = contour(), P = [], N = [], I = [];
  for (const [r, y] of c) for (let j = 0; j <= seg; j++) {
    const a = j / seg * 2 * Math.PI, b = bendAt(y), p = [r * Math.cos(a) + b[0], y, r * Math.sin(a) + b[1]], e = 2e-3;
    P.push(...p);
    N.push(...V.norm([0, 1, 2].map(k => { const u = p.slice(), v = p.slice(); u[k] += e; v[k] -= e; return sd3(u) - sd3(v); })));
  }
  grid(I, c.length - 1, seg); return { P, N, I };
}
function ballMesh(cy, R, seg = 96, rows = 64) {
  const P = [], N = [], I = [];
  for (let i = 0; i <= rows; i++) for (let j = 0; j <= seg; j++) {
    const t = Math.PI * i / rows, a = j / seg * 2 * Math.PI, n = [Math.sin(t) * Math.cos(a), -Math.cos(t), Math.sin(t) * Math.sin(a)];
    P.push(n[0] * R, n[1] * R + cy, n[2] * R); N.push(...n);
  }
  grid(I, rows, seg); return { P, N, I };
}
function tube(cen, rad, m, seg, caps) {       // труба переменного радиуса вдоль кривой
  const P = [], N = [], I = [], M = m + (caps ? 2 : 0);
  for (let i = 0; i <= M; i++) {
    const t = Math.min(1, i / m), c = cen(t), T = V.norm(V.sub(cen(t + .01), cen(t - .01))), U = V.norm(V.cross(T, Math.abs(T[2]) > .9 ? [1, 0, 0] : [0, 0, 1])), W = V.cross(T, U);
    const cap = i > m, rr = i === m + 2 ? 0 : rad(t, 0) * (i === m + 1 ? .86 : 1), lift = cap ? .006 : 0;
    for (let j = 0; j <= seg; j++) {
      const a = j / seg * 2 * Math.PI, d = V.add(V.mul(U, Math.cos(a)), V.mul(W, Math.sin(a))), k = caps ? 1 + .05 * Math.cos(3 * a + t * 5) + .03 * Math.cos(7 * a - t * 9) : 1;
      P.push(...V.add(V.add(c, V.mul(T, lift)), V.mul(d, rr * k))); N.push(...(cap ? V.norm(V.add(T, V.mul(d, i === m + 1 ? .5 : 0))) : d));
    }
  }
  grid(I, M, seg, true); return { P, N, I };
}
function stemMesh() {
  const b = bendAt(.78);
  return tube(t => [b[0] + .02 * t + .16 * t * t, .70 + .47 * t, b[1] - .02 * t - .05 * t * t],
    t => .034 - .012 * smooth(0, .45, t) + .016 * smooth(.72, 1, t) + .02 * (1 - smooth(0, .16, t)), 40, 28, true);
}
function leafMesh() {                          // лист: пластина с желобком и чеканными жилками
  const P = [], N = [], I = [], m = 160, s = 72, b = bendAt(.78), B = [b[0] + .045, .90, b[1] + .012];
  const rib = u => [B[0] + .66 * u - .05 * u * u, B[1] + .36 * Math.sin(u * 1.75) - .13 * u * u, B[2] + .26 * u - .10 * u * u];
  const width = u => .205 * Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(clamp(u * .99 + .006, 0, 1), .74))), .92);
  const pt = (u, v) => {
    const c = rib(u), T = V.norm(V.sub(rib(u + .01), rib(u - .01))), S = V.norm(V.cross(T, [-.18, .62, .80])), U = V.cross(S, T), w = width(u);
    const k = u * 8.2 - Math.abs(v) * 1.55, f = k - Math.floor(k), vein = .0075 * Math.exp(-Math.pow((f - .5) / .085, 2)) * (1 - Math.abs(v) * .75) * smooth(0, .09, w);
    return V.add(V.add(c, V.mul(S, v * w)), V.mul(U, .30 * w * v * v + .016 * Math.sin(u * 7 + v * 1.5) * v * v + vein - .016 * Math.exp(-v * v * 220)));
  };
  for (let i = 0; i <= m; i++) for (let j = 0; j <= s; j++) {
    const u = i / m, v = j / s * 2 - 1, e = .004;
    P.push(...pt(u, v)); N.push(...V.norm(V.cross(V.sub(pt(u, v + e), pt(u, v - e)), V.sub(pt(Math.min(1, u + e), v), pt(Math.max(0, u - e), v)))));
  }
  grid(I, m, s); return { P, N, I };
}
function ringMesh(R, w, h, seg = 160) {        // кольцо с прямоугольным сечением и фасками
  const c = Math.min(w, h) * .28, pr = [[-w, -h + c], [-w, h - c], [-w + c, h], [w - c, h], [w, h - c], [w, -h + c], [w - c, -h], [-w + c, -h]], P = [], N = [], I = [];
  for (let k = 0; k < 8; k++) {
    const a = pr[k], b = pr[(k + 1) % 8], n = V.norm([b[1] - a[1], a[0] - b[0], 0]), base = P.length / 3;
    for (const q of [a, b]) for (let j = 0; j <= seg; j++) { const t = j / seg * 2 * Math.PI, cs = Math.cos(t), sn = Math.sin(t); P.push((R + q[0]) * cs, q[1], (R + q[0]) * sn); N.push(-n[0] * cs, -n[1], -n[0] * sn); }
    for (let j = 0; j < seg; j++) { const x = base + j, y = x + seg + 1; I.push(x, x + 1, y, x + 1, y + 1, y); }
  }
  return { P, N, I };
}
function foilMesh(seg = 220) {                 // воздушный шар из фольги: две сваренные половины, складки у шва
  const c = contour(.011), P = [], N = [], I = [], n = c.length; let s = 0; const arc = c.map((p, i) => s += i ? Math.hypot(p[0] - c[i - 1][0], p[1] - c[i - 1][1]) : 0);
  const pos = (i, j) => {
    const [r, y] = c[i], a = j / seg * 2 * Math.PI, q = Math.cos(a), z0 = Math.sin(a), b = bendAt(y), d = r * (1 - Math.abs(q)), l = arc[i];
    const side = q > 0 ? 1 : 1.7, ph = l * 58 * (1 + .05 * Math.sin(l * 7 + side)) + 1.6 * Math.sin(l * 11 * side) + side * 2, fade = smooth(0, .16, r), calm = 1 - smooth(.30, .80, d / (r + 1e-6));
    const w = Math.exp(-d / .060) * fade * calm, w2 = Math.exp(-d / .15) * fade * calm, k = Math.sin(ph), k2 = Math.sin(ph * .47 + 1.3 * side);
    const T = .78 * Math.pow(r, .92), puff = Math.sign(z0) * Math.pow(Math.abs(z0), .86);
    return [r * q * (1 - .030 * w * (k * .5 + .5) - .012 * w2 * k2) + b[0], y + .010 * w * k, T * puff * (1 + .24 * w * k + .085 * w2 * k2) + b[1]];
  };
  for (let i = 0; i < n; i++) for (let j = 0; j <= seg; j++) P.push(...pos(i, j));
  const at = (i, j) => { const k = (clamp(i, 0, n - 1) * (seg + 1) + ((j % seg) + seg) % seg) * 3; return [P[k], P[k + 1], P[k + 2]]; };
  for (let i = 0; i < n; i++) for (let j = 0; j <= seg; j++) { const t = V.cross(V.sub(at(i + 1, j), at(i - 1, j)), V.sub(at(i, j + 1), at(i, j - 1))); N.push(...(Math.hypot(...t) < 1e-9 ? [0, i ? 1 : -1, 0] : V.mul(V.norm(t), -1))); }
  grid(I, n - 1, seg);
  // сварной кант по контуру
  for (const sgn of [1, -1]) {
    const base = P.length / 3; for (let i = 0; i < n; i++) { const [r, y] = c[i], b = bendAt(y), p = c[Math.max(0, i - 1)], q = c[Math.min(n - 1, i + 1)], t = V.norm([q[0] - p[0], q[1] - p[1], 0]), o = [t[1], -t[0]], w = .040 * smooth(0, .05, r), z = .010 * Math.sin(arc[i] * 60 + sgn); P.push(sgn * (r - .012) + b[0], y, b[1], sgn * (r + o[0] * w) + b[0], y + o[1] * w, b[1] + z); const nn = V.norm([.35 * Math.sin(arc[i] * 60 + sgn), .1, 1]); N.push(...nn, ...nn); }
    for (let i = 0; i < n - 1; i++) { const a = base + i * 2; I.push(a, a + 1, a + 2, a + 1, a + 3, a + 2, a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  }
  return { P, N, I };
}
function ribbonMesh() {                         // вьющаяся лента под шаром
  const P = [], N = [], I = [], m = 260, cen = t => [.055 * Math.sin(t * 12) * smooth(0, .3, t) + .03 * t, -1.0 - .36 * t, .055 * Math.cos(t * 12) * smooth(0, .3, t)];
  for (let i = 0; i <= m; i++) { const t = i / m, c = cen(t), T = V.norm(V.sub(cen(t + .003), cen(t - .003))), S = V.norm([.35 * Math.sin(t * 12), 1, .35 * Math.cos(t * 12)]), n = V.norm(V.cross(T, S)); for (const q of [-1, 1]) { P.push(...V.add(c, V.mul(S, q * .016))); N.push(...n); } }
  grid(I, m, 1); return { P, N, I };
}
function hookMesh() {                           // подвес ёлочной игрушки: петля и шнур
  const b = bendAt(.78), top = [b[0] + .18, 1.17, b[1] - .07], c = [top[0] + .012, top[1] + .072, top[2]], loop = tube(t => [c[0] + .062 * Math.cos(t * 6.2832), c[1] + .062 * Math.sin(t * 6.2832), c[2]], () => .010, 48, 12);
  return join(loop, tube(t => [c[0] + .010 * Math.sin(t * 9), c[1] + .06 + 3.4 * t, c[2]], t => .0065 + .0012 * Math.sin(t * 900), 400, 8));
}
const join = (...ms) => { const o = { P: [], N: [], I: [] }; for (const m of ms) { const b = o.P.length / 3; o.P = o.P.concat(m.P); o.N = o.N.concat(m.N); o.I = o.I.concat(m.I.map(i => i + b)); } return o; };
const moved = (m, d) => ({ P: m.P.map((x, i) => x + d[i % 3]), N: m.N, I: m.I });

/* ---------- свет студии ---------- */
const HEAD = `#version 300 es
precision highp float;precision highp int;
uniform vec3 uCam;uniform mat3 uRot;uniform float uTime,uLevel,uGlow,uExpo,uSat,uMirror,uMirrorK,uPane;
uniform vec3 uSeed[5];uniform float uSeedK[5];uniform vec3 uSeedCol,uField,uFieldHi,uKey,uRim,uTop,uFloor;
`;
const ENV = `
const vec3 LK=vec3(-.7655,.3926,.5104),LR=vec3(.9651,.1245,-.2283),LF=vec3(.5970,.0995,.7960),LT=vec3(.1184,.9880,.0988);
float box(vec3 d,vec3 L,vec3 U,vec2 s,float r){
  float z=dot(d,L);if(z<=.02)return 0.;
  vec3 R=normalize(cross(U,L)),W=cross(L,R);vec2 q=vec2(dot(d,R),dot(d,W))/z;
  vec2 e=vec2(.012+r*.9),a=smoothstep(s+e,s-e,abs(q));
  float m=1.;
  if(uPane>.5&&r<.25){float k=.010+r*.6;m=smoothstep(.016-k,.016+k,abs(q.x))*smoothstep(.016-k,.016+k,abs(fract(q.y/.62+.5)-.5)*.62);m=mix(m,1.,r*4.);}
  return a.x*a.y*m*mix(1.,.56,smoothstep(-s.y,s.y,-q.y));
}
float strip(vec3 d,vec3 L,vec3 U,vec2 s,float r){
  float z=dot(d,L);if(z<=.02)return 0.;
  vec3 R=normalize(cross(U,L)),W=cross(L,R);vec2 q=vec2(dot(d,R),dot(d,W))/z,e=vec2(.012+r*.9),a=smoothstep(s+e,s-e,abs(q));
  return a.x*a.y;
}
vec3 env(vec3 d,float r){
  float h=d.y*.5+.5;
  vec3 c=mix(uField*.42,uFieldHi,smoothstep(.18,.95,h))+uFieldHi*.35*exp(-abs(d.y)*5.);
  float soft=1./(1.+r*r*7.);
  c+=uKey*soft*box(d,LK,vec3(0,1,0),vec2(.42,.98),r);
  c+=uRim*soft*(strip(d,LR,vec3(0,1,0),vec2(.16,1.25),r)+.38*strip(d,LF,vec3(0,1,0),vec2(.05,.80),r));
  c+=uTop*strip(d,LT,vec3(0,0,1),vec2(.85,.50),r+.10);
  return mix(c,uFloor,smoothstep(-.10,-.55,d.y)*.85);
}
vec3 aces(vec3 x){return (x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);}
vec3 tone(vec3 x){
  x=max(x,0.)*uExpo;float l=dot(x,vec3(.2126,.7152,.0722));
  vec3 c=mix(aces(x),min(x*(aces(vec3(l)).x/max(l,1e-4)),1.),.35);
  c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,uSat);return pow(clamp(c,0.,1.),vec3(1./2.2));
}
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec4 finish(vec3 c,float vY){
  c=tone(c)+(hash(gl_FragCoord.xy)+hash(gl_FragCoord.xy+17.)-1.)/255.;
  float k=uMirror>.5?uMirrorK*exp(-max(vY,0.)*4.2):1.;return vec4(c*k,k);
}`;
const VS = `#version 300 es
in vec3 aP,aN;uniform mat4 uPV;uniform mat3 uRot,uLoc;uniform vec3 uOff;uniform float uMirror,uFloorAt;out vec3 vP,vN,vL;out float vY;
void main(){
  vL=aP;vP=uLoc*aP+uOff;vN=uLoc*aN;vec3 w=uRot*vP;vY=w.y-uFloorAt;
  if(uMirror>.5)w.y=2.*uFloorAt-w.y;gl_Position=uPV*vec4(w,1.);
}`;

/* ---------- стекло со светом внутри ---------- */
const GLASS = HEAD + SHAPE + ENV + `
uniform vec3 uTint,uScat;uniform float uFall;
in vec3 vP,vN,vL;in float vY;out vec4 o;
vec3 seeds(vec3 a,vec3 d,float L){                 // точный интеграл свечения косточек вдоль отрезка
  vec3 s=vec3(0.);
  for(int i=0;i<5;i++){vec3 q=uSeed[i]-a;float t0=dot(q,d),h=sqrt(max(dot(q,q)-t0*t0,0.)+.00022);
    s+=uSeedK[i]*(atan((L-t0)/h)+atan(t0/h))/h*exp(-(uTint*.9+uFall)*h);}
  return uSeedCol*s;
}
float inside(vec3 p,vec3 d){float t=.02;for(int i=0;i<26;i++){float k=-sd(p+d*t);if(k<.0012)break;t+=k;}return min(t,3.);}
vec3 through(vec3 d,vec3 n,float ior,vec3 alt){vec3 q=refract(d,n,ior);return dot(q,q)>0.?q:alt;}
void main(){
  vec3 N=normalize(vN),I=normalize(vP-uCam);
  float F=.04+.96*pow(1.-clamp(-dot(N,I),0.,1.),5.);
  vec3 refl=env(uRot*reflect(I,N),0.),T=refract(I,N,1./1.5);
  float L=inside(vP-N*.004,T);vec3 E=vP+T*L,Ne=grad(E),abso=exp(-uTint*L);
  float c1=clamp(dot(Ne,T),0.,1.),s2=2.25*(1.-c1*c1),Fo=s2>=1.?1.:.04+.96*pow(1.-sqrt(1.-s2),5.);
  vec3 outc=vec3(env(uRot*through(T,-Ne,1.485,T),0.).r,env(uRot*through(T,-Ne,1.50,T),0.).g,env(uRot*through(T,-Ne,1.518,T),0.).b);
  vec3 col=(1.-Fo)*outc*abso;
  vec3 T2=reflect(T,-Ne);float L2=inside(E-Ne*.004,T2);vec3 E2=E+T2*L2,N2=grad(E2);
  col+=Fo*(env(uRot*through(T2,-N2,1.5,reflect(T2,-N2)),.02)*abso*exp(-uTint*L2)+seeds(E,T2,L2)*abso*.8);
  col+=uScat*(1.-exp(-L*1.3))*(.35+.65*smoothstep(-1.,.7,vP.y))*(.55+.45*dot(uRot*Ne,LK));
  col+=seeds(vP,T,L)*mix(vec3(1.),abso,.75);
  o=finish(col*(1.-F)+refl*F,vY);
}`;

/* ---------- непрозрачные материалы ---------- */
const SOLID = HEAD + SHAPE + ENV + `
uniform vec3 uBase,uBase2;uniform vec4 uMat,uMat2;   // шероховатость, металл, лак, просвет | плёнка, —, свечение края, диффузный
uniform sampler2D uTex;
in vec3 vP,vN,vL;in float vY;out vec4 o;
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  float a=hash(i.xy+i.z*17.13),b=hash(i.xy+vec2(1,0)+i.z*17.13),c=hash(i.xy+vec2(0,1)+i.z*17.13),d=hash(i.xy+1.+i.z*17.13);
  float e=hash(i.xy+(i.z+1.)*17.13),g=hash(i.xy+vec2(1,0)+(i.z+1.)*17.13),h=hash(i.xy+vec2(0,1)+(i.z+1.)*17.13),k=hash(i.xy+1.+(i.z+1.)*17.13);
  return mix(mix(mix(a,b,f.x),mix(c,d,f.x),f.y),mix(mix(e,g,f.x),mix(h,k,f.x),f.y),f.z);}
#ifdef CRACKLE
vec3 h3(vec3 q){q=fract(q*vec3(.1031,.1030,.0973));q+=dot(q,q.yxz+33.33);return fract((q.xxy+q.yxx)*q.zyx);}
float cells(vec3 p,vec3 n,out vec3 id){              // расстояние по поверхности до границы ячейки
  vec3 c=floor(p),f=p-c,A=vec3(9.),B=A;float a=99.,b=99.;id=c;
  for(int i=0;i<27;i++){vec3 g=vec3(i%3,i/3%3,i/9)-1.,r=g+.08+.84*h3(c+g+50.)-f;float d=dot(r,r);if(d<a){b=a;B=A;a=d;A=r;id=c+g;}else if(d<b){b=d;B=r;}}
  vec3 m=B-A;float l=length(m),k=dot(m/l,n);return (b-a)*.5/(l*sqrt(max(1.-k*k,.06)));
}
#endif
#ifdef BANDS
float ln(float x,float k){float i=floor(x),f=x-i;return mix(hash(vec2(i,k)),hash(vec2(i+1.,k)),f*f*(3.-2.*f));}
#endif
void main(){
  vec3 I=normalize(vP-uCam),N=normalize(vN);
  float side=1.;
#ifdef TWOSIDED
  if(dot(N,I)>0.)N=-N;
#endif
  vec3 base=uBase;float rough=uMat.x,metal=uMat.y,coat=uMat.z,extra=0.;
#ifdef BRUSHED
  rough+=.08*hash(floor(vL.xy*170.))*hash(floor(vL.yz*90.));
#endif
#ifdef PAINT
  vec3 b=bend(vP);vec2 uv=vec2(atan(b.x,b.z)/6.28318+.5,(vP.y+1.)/1.86);
  vec2 gx=dFdx(uv),gy=dFdy(uv);gx.x-=floor(gx.x+.5);gy.x-=floor(gy.x+.5);
  vec4 tx=textureGrad(uTex,vec2(uv.x,1.-uv.y),gx*vec2(1.,-1.),gy*vec2(1.,-1.));
  vec3 dye=tx.rgb/max(tx.a,.004);base=mix(uBase,dye*dye*1.25,tx.a);extra=tx.a;
#ifdef GILT
  float au=smoothstep(.42,.60,dye.g/max(dye.r,.01))*tx.a;metal=au*.92;      // золото узнаём по цвету краски: оно отражает студию, красное — нет
  base*=mix(1.,.78+.44*vn(vP*vec3(34.,60.,34.)),au);rough=mix(rough,.30,au);
#endif
#ifdef MIRRORGLASS
  metal*=1.-tx.a;rough=mix(rough,.62+.3*hash(floor(vP.xy*260.)),tx.a);coat*=1.-tx.a;
#endif
  N=normalize(N+.010*(vec3(vn(vP*9.),vn(vP*9.+7.),vn(vP*9.+13.))-.5));
#endif
#ifdef FOIL
  N=normalize(N+.045*(vec3(vn(vL*4.),vn(vL*4.+9.),vn(vL*4.+17.))-.5));
#endif
#ifdef BUMP
  vec3 qx=dFdx(vP),qy=dFdy(vP);float pix=.5*(length(qx)+length(qy)),hgt=0.;      // размер точки экрана на поверхности: тоньше него линии бледнеют, а не рябят
#endif
#ifdef CRACKLE
  vec3 w=vP+.055*(vec3(vn(vP*3.1),vn(vP*3.1+9.),vn(vP*3.1+21.))-.5),id,i2;
  float e1=cells(w*2.7,N,id)/2.7,e2=cells(w*6.6+id*3.7,N,i2)/6.6;             // мелкая сетка своя в каждом осколке: трещина упирается в старую трещину
  float k1=smoothstep(.0032+pix,.0032-pix*.3,e1)*min(1.,.0052/pix),k2=smoothstep(.0014+pix,.0014-pix*.3,e2)*min(1.,.0030/pix);
  float pool=vn(vP*1.7+3.),tone=hash(id.xy+id.z*7.);
  base=mix(base*vec3(.80,.90,.86),base*vec3(1.10,1.06,1.04),smoothstep(.2,.8,pool*.75+tone*.25));
  base=mix(base,vec3(.30,.29,.20),.40*smoothstep(.62,.80,vP.y));                                   // у горлышка глазурь тоньше, просвечивает глина
  base=mix(base,uBase2*1.9,k2*.50);base=mix(base,uBase2,k1*.74);
  // золотые швы: один скол через всю грушу и два коротких от него
  vec3 g=vP+.10*(vec3(vn(vP*2.3+5.),vn(vP*2.3+31.),vn(vP*2.3+47.))-.5)+.022*(vec3(vn(vP*9.),vn(vP*9.+3.),vn(vP*9.+6.))-.5);
  const vec3 n1=vec3(.6529,.7372,-.1738),n2=vec3(.8840,-.4420,.1520),n3=vec3(-.3482,.9000,.2620);
  float s1=dot(g,n1)+.075,s2=dot(g,n2)-.215,s3=dot(g,n3)+.50,wd=.0125*(.7+.6*vn(vP*7.));
  float t1=abs(s1)/sqrt(max(1.-pow(dot(n1,N),2.),.1)),t2=max(abs(s2)/sqrt(max(1.-pow(dot(n2,N),2.),.1)),s1),t3=max(abs(s3)/sqrt(max(1.-pow(dot(n3,N),2.),.1)),max(s1,s2));
  float seam=min(t1,min(t2,t3)),au=smoothstep(wd+pix*.8,wd-pix*.8,seam);
  base=mix(base,vec3(.80,.50,.16),au);metal=au;coat*=1.-au;rough=mix(rough,.24,au);extra=au;
  float hill=1.-min(seam/(wd*1.15),1.);hgt=.0060*hill*hill*(3.-2.*hill);
#endif
#ifdef BANDS
  vec3 w=vP+.16*(vec3(vn(vP*1.9+4.),vn(vP*1.9+14.),vn(vP*1.9+27.))-.5)+.060*(vec3(vn(vP*6.),vn(vP*6.+8.),vn(vP*6.+19.))-.5);
  const vec4 nod[9]=vec4[9](vec4(.34,-.42,.50,1.),vec4(-.62,-.74,.20,.80),vec4(-.40,.30,.12,.86),vec4(.72,.10,-.05,.92),vec4(.42,.72,.16,1.2),vec4(.10,-1.0,.30,1.1),vec4(.30,-.30,-.62,1.),vec4(-.55,-.10,-.42,1.1),vec4(-.10,.60,-.30,1.4));
  float d=9.;for(int i=0;i<9;i++)d=smin(d,length((w-nod[i].xyz)*vec3(1.,.82,1.))*nod[i].w,.035);      // слои соседних почек встречаются уголком
  float fade=1./(1.+pow(pix*70.,2.)),z=d+3.1;
  float band=.36*ln(z*13.,1.)+.40*ln(z*41.,2.)+.24*mix(.5,ln(z*96.,3.),fade);
  float thin=smoothstep(.62,.74,ln(z*64.,5.))*fade;
  base=mix(uBase2,uBase,smoothstep(.26,.60,band));base=mix(base,vec3(.085,.32,.205),smoothstep(.54,.78,band)*.92);
  base=mix(base,uBase2,thin*.60);base*=.72+.56*vn(w*24.)*(.6+.8*vn(vP*2.2+40.));                 // шелковистые волокна камня
#endif
#ifdef GRAIN
  vec3 g=vP+.10*(vec3(vn(vP*vec3(2.6,.9,2.6)),0.,vn(vP*vec3(2.6,.9,2.6)+11.))-.5);
  g.xz+=vec2(.26,-.60)+vec2(.16,-.10)*g.y;                                    // ось ствола наклонена и лежит в стороне: слои выходят на бок «свечой»
  float yr=length(g.xz)*19.;yr+=1.8*vn(vec3(yr*.35,g.y*.7,2.))+.9*vn(vP*vec3(6.,1.6,6.));float ring=fract(yr),yi=floor(yr);
  float late=smoothstep(.25,.93,ring)*smoothstep(1.,.955,ring),fib=vn(vec3(g.x*95.,g.y*5.,g.z*95.)),fib2=vn(vec3(g.x*38.,g.y*1.6,g.z*38.)+7.);
  float tone=.55*vn(vP*vec3(2.2,.8,2.2)+30.)+.45*hash(vec2(yi,3.));
  base=mix(uBase,uBase2,clamp(late*.42+tone*.78-.18,0.,1.));base*=.66+.36*fib+.36*fib2;
  vec3 bw=bend(vP);float pore=smoothstep(.66,.84,vn(vec3(atan(bw.x,bw.z)*64.,vP.y*8.,3.)))*(1.-.6*ring);      // поры вытянуты вдоль волокон
  base*=1.-.38*pore;hgt=-.0006*fib;rough+=.10*pore;coat*=1.-.8*pore;
#endif
#ifdef WEAVE
  vec3 bw=bend(vP);vec2 q=vec2(atan(bw.x,bw.z)/6.28318*168.,vP.y*44.)+.22*(vec2(vn(vP*7.),vn(vP*7.+9.))-.5),qi=floor(q),qf=abs(fract(q)-.5)*2.;
  float wa=sqrt(max(1.-qf.x*qf.x,0.))*(.72+.5*vn(vec3(qi.x*7.,q.y*.22,1.))),we=sqrt(max(1.-qf.y*qf.y,0.))*(.72+.5*vn(vec3(qi.y*7.,q.x*.22,8.)));      // нить то толще, то тоньше
  float fine=1./(1.+pow(pix*30.,2.)),up=cos(3.14159*(q.y-.5+qi.x))*(1.-qf.x*qf.x)-cos(3.14159*(q.x-.5+qi.y))*(1.-qf.y*qf.y),cloth=mix(we,wa,smoothstep(-.5,.5,up))*(.80+.25*abs(up));
  float worn=smoothstep(-.93,-.78,vP.y)*smoothstep(.60,.44,vP.y);worn*=.62+.38*smoothstep(.25,.6,vn(vP*2.4+2.));     // у горла и у донца глину загладили
  cloth=mix(.55,clamp(cloth,0.,1.1),worn*fine);hgt=.0042*cloth+.0016*vn(vP*48.);
  base*=mix(vec3(.46,.40,.33),vec3(1.10),smoothstep(-.10,.72,cloth))*(1.+.10*clamp(up,-1.,1.)*worn*fine);base*=.93+.14*vn(vP*5.);base=mix(base,uBase2,.30*smoothstep(.74,.88,vn(vP*60.)));
#endif
#ifdef BUMP
  {vec3 r1=cross(qy,N),r2=cross(N,qx);float dt=dot(qx,r1);N=normalize(abs(dt)*N-sign(dt)*(dFdx(hgt)*r1+dFdy(hgt)*r2));}
#endif
  {vec3 a=dFdx(N),b=dFdy(N);rough=sqrt(rough*rough+min(.16,.55*(dot(a,a)+dot(b,b))));}   // мелкие складки не мерцают
  vec3 Nw=uRot*N,R=uRot*reflect(I,N);float nv=clamp(-dot(N,I),0.,1.),f5=pow(1.-nv,5.);
#ifdef PEARL
  float ph=.95*nv+.38*vn(vP*1.5)+.16*vP.y;vec3 film=.5+.5*cos(6.28318*(ph*vec3(1.,1.10,1.24)+vec3(.05,.34,.60)));
  base=mix(base,base*(.70+.55*film),uMat2.x*(.35+.65*(1.-nv)));
#endif
  float ao=.42+.58*smoothstep(FLOORY,FLOORY+.55,vP.y);
#ifdef CAVITY
  ao*=clamp(sd(vP+N*.16)/.147,.25,1.);
#endif
  vec3 irr=uKey*.62*pow(max(dot(Nw,LK)*.5+.5,0.),2.4)+uRim*.20*pow(max(dot(Nw,LR)*.5+.5,0.),3.)+uTop*.55*max(Nw.y*.5+.5,0.)
          +mix(uFloor,uFieldHi,Nw.y*.5+.5)*.9;
  vec3 dif=base*irr*(1.-metal)*uMat2.w*ao;
  vec3 F0=mix(vec3(.04),base,metal),Fr=F0+(max(vec3(1.-rough),F0)-F0)*f5;
  vec3 c=dif+env(R,rough)*Fr*mix(1.,ao,.6);
#ifdef PEARL
  c+=env(R,.20)*film*uMat2.x*.13*(.3+f5)+uKey*film*.10*uMat2.x*pow(max(dot(R,LK),0.),7.);
#endif
  if(coat>0.)c=c*(1.-coat*(.04+.96*f5))+env(R,0.)*coat*(.04+.96*f5);
  vec3 lit=vec3(0.);
  for(int i=0;i<5;i++){vec3 q=uSeed[i]-vP;lit+=uSeedK[i]/(1.+dot(q,q)*14.);}
  c+=uSeedCol*lit*(uMat.w*(1.-extra*.72)*mix(vec3(1.),base,.8)+metal*F0*2.4*step(uMat.w,.0001));
  c+=uSeedCol*uMat2.z*f5*9.;
  o=finish(c,vY);
}`.replace(/FLOORY/g, FLOOR.toFixed(3));

/* ---------- фон: тень, каустика, ореол ---------- */
const TRI = `#version 300 es
out vec2 u;void main(){u=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;gl_Position=vec4(u,0.,1.);}`;
const BACK = HEAD + ENV + `
in vec2 u;out vec4 o;uniform vec2 uHalf,uC,uOrg;uniform vec3 uPool;uniform vec4 uGround,uWall;   // uGround: тень, каустика, ореол, высота пола; uWall: свет на стене
void main(){
  vec2 p=u*uHalf-uOrg,q=p-vec2(uC.x,uGround.w);
  float e=length(q*vec2(1.,4.6)),below=smoothstep(.07,-.05,q.y);
  float sh=(.92*exp(-pow(e/.30,2.))+.46*exp(-pow(e/.62,2.))+.16*exp(-pow(e/1.25,2.)))*mix(.25,1.,below)*uGround.x;
  float d=length((p-uC)*vec2(1.12,.92));
  vec3 lit=uSeedCol/max(max(max(uSeedCol.r,uSeedCol.g),uSeedCol.b),1e-4);
  vec2 c=(q-vec2(.10,-.035))*vec2(1.,4.4);float cr=length(c);
  float pool=below*uGround.y*(.20*exp(-pow(cr/.75,2.))+.42*exp(-pow((cr-.50)/.13,2.))*smoothstep(.55,-.45,c.x*-.6+c.y));
  vec3 add=lit*uGlow*uGround.z*(.05*exp(-d*1.15)+.06*exp(-max(d-.50,0.)*4.2))+uPool*uGlow*pool;
  vec2 w=(p-vec2(-.35,.62))*vec2(.62,.80);float wall=exp(-dot(w,w)*.55),table=smoothstep(.02,-1.1,q.y);
  add+=uWall.rgb*uWall.w*(wall*(1.-.55*table)+.30*table*exp(-pow(length(q*vec2(.55,1.))*.8,2.)));
  float n=(hash(gl_FragCoord.xy)+hash(gl_FragCoord.xy+17.)-1.)/255.;
  o=vec4(max(add+n,0.),clamp(sh*.62-min(n,0.),0.,1.));
}`;

/* ---------- голограмма: грушу держат кольца, радиус колец дрожит от голоса ---------- */
const HVS = `#version 300 es
in vec4 aA,aB;uniform mat4 uPV;uniform mat3 uRot,uFix;uniform vec2 uPx;uniform float uTime,uLevel,uW;out float vA,vE;
// aA: точка и сторона ленты; aB: следующая точка и вид линии (0 — кольцо, 1 — лист, 2 — шкала)
vec3 shake(vec3 p){
  float a=atan(p.z,p.x),y=p.y,w=sin(a*7.+y*9.-uTime*5.)*.5+sin(a*13.-y*17.+uTime*7.3)*.3+sin(a*3.+y*31.+uTime*3.1)*.4;
  p.xz*=1.+uLevel*.17*w*smoothstep(-1.,-.25,y);return p;
}
void main(){
  bool ring=aB.w<.5,dial=aB.w>1.5;vec3 p=ring?shake(aA.xyz):aA.xyz,q=ring?shake(aB.xyz):aB.xyz;
  mat3 M=dial?uFix:uRot;vec3 w=M*p;vec4 c=uPV*vec4(w,1.),d=uPV*vec4(M*q,1.);
  vec2 s=normalize((d.xy/d.w-c.xy/c.w)/uPx+vec2(1e-5,0.)),n=vec2(-s.y,s.x);
  c.xy+=n*aA.w*uW*(dial?.85:1.)*uPx*c.w;gl_Position=c;vE=aA.w;
  float depth=smoothstep(-.70,.70,w.z),scan=exp(-pow((aA.y-(mod(uTime*.30,3.0)-1.4))/.11,2.));
  vA=ring?(.12+.74*depth)*(.70+.30*sin(aA.y*46.))+scan*.6*(.25+.75*depth):dial?.10+.42*depth:.88;
}`;
const HFS = `#version 300 es
precision highp float;in float vA,vE;out vec4 o;uniform vec3 uInk;uniform float uGlow;
void main(){float a=vA*smoothstep(1.,.35,abs(vE))*uGlow;o=vec4(uInk*a,a*.35);}`;

/* ---------- перенос кадра двойной чёткости на холст: каждый пиксель — среднее из четырёх ---------- */
const COPY = `#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D uPic;uniform vec4 uBox;
void main(){o=texture(uPic,(gl_FragCoord.xy-uBox.xy)*uBox.zw);}`;

/* ---------- терминал: картинка из знаков ---------- */
const ASCII = `#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D uPic,uFont;uniform vec2 uGrid,uCell;uniform vec3 uInk;uniform float uCount,uTime,uGlow,uGamma;
void main(){
  vec2 g=(u*.5+.5)*uGrid,cell=floor(g),f=fract(g);
  vec4 t=textureLod(uPic,(cell+.5)/uGrid,0.);
  float l=t.a>.02?clamp(pow(dot(t.rgb,vec3(.3,.59,.11)),uGamma),0.,1.):0.;
  float n=floor(l*(uCount-1.)+.5);
  float m=t.a>.02?textureLod(uFont,vec2((n+f.x)/uCount,1.-f.y),0.).r:0.;
  vec4 b=textureLod(uPic,(g)/uGrid,1.5);float bl=b.a*dot(b.rgb,vec3(.33));
  float line=.86+.14*step(.5,fract(gl_FragCoord.y*.5));
  vec3 c=uInk*(m*(.34+.90*l)*line+bl*.10)*uGlow;
  o=vec4(c,max(m*.0,0.));
}`;

/* ---------- снег ---------- */
const SVS = `#version 300 es
in vec4 aR;uniform mat4 uPV;uniform float uTime,uLevel,uDpr;out float vA;
void main(){
  float v=.10+.12*aR.w;float y=1.75-mod(aR.y+uTime*v,3.3);
  float x=aR.x+.10*sin(uTime*(.5+aR.w)+aR.z*7.)+.02*sin(uTime*2.1+aR.y*9.);
  vec4 c=uPV*vec4(x,y,aR.z,1.);gl_Position=c;gl_PointSize=(5.+9.*aR.w)*uDpr*(6.4/c.w);vA=(.16+.55*aR.w)*smoothstep(1.75,1.35,y)*smoothstep(-1.5,-1.1,y);
}`;
const SFS = `#version 300 es
precision highp float;in float vA;out vec4 o;void main(){float d=length(gl_PointCoord*2.-1.);float a=vA*smoothstep(1.,.1,d);o=vec4(vec3(1.,.985,.96)*a,a);}`;

/* ---------- роспись фарфора (холст -> текстура) ---------- */
function paintPorcelain(w = 2048, h = 1152) {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const c = cv.getContext('2d');
  const deep = '#1b2f7c', mid = '#3558b4', pale = '#93aee4';
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const Y = y => (1 - (y + 1) / 1.86) * h;                 // высота на груше -> строка текстуры
  // мазок гжели: одна сторона тёмная, другая светлая
  const stroke = (x, y, len, wid, ang, k = 1) => {
    c.save(); c.translate(x, y); c.rotate(ang);
    const g = c.createLinearGradient(0, -wid / 2, 0, wid / 2); g.addColorStop(0, deep); g.addColorStop(.42, mid); g.addColorStop(1, pale);
    c.fillStyle = g; c.globalAlpha = k; c.beginPath(); c.moveTo(0, 0);
    c.bezierCurveTo(len * .22, -wid * .72, len * .74, -wid * .60, len, 0); c.bezierCurveTo(len * .70, wid * .46, len * .26, wid * .56, 0, 0); c.fill(); c.restore();
  };
  const vein = (pts, wd, col = deep) => { c.strokeStyle = col; c.lineWidth = wd; c.lineCap = 'round'; c.lineJoin = 'round'; c.beginPath(); c.moveTo(...pts[0]); for (let i = 1; i < pts.length - 1; i++) { const m = [(pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2]; c.quadraticCurveTo(...pts[i], ...m); } c.lineTo(...pts[pts.length - 1]); c.stroke(); };
  const flower = (x, y, r, a0) => {
    for (let i = 0; i < 5; i++) { const a = a0 + i / 5 * 6.283; stroke(x + Math.cos(a) * r * .16, y + Math.sin(a) * r * .16, r, r * .86, a, 1); }
    for (let i = 0; i < 5; i++) { const a = a0 + (i + .5) / 5 * 6.283; stroke(x + Math.cos(a) * r * .2, y + Math.sin(a) * r * .2, r * .62, r * .20, a, .55); }
    c.fillStyle = '#f7faff'; c.beginPath(); c.arc(x, y, r * .20, 0, 7); c.fill();
    c.fillStyle = deep; for (let i = 0; i < 9; i++) { const a = i / 9 * 6.283; c.beginPath(); c.arc(x + Math.cos(a) * r * .17, y + Math.sin(a) * r * .17, r * .034, 0, 7); c.fill(); } c.beginPath(); c.arc(x, y, r * .06, 0, 7); c.fill();
  };
  const leaf = (x, y, l, a, k = 1) => { stroke(x, y, l, l * .46, a, k); c.save(); c.translate(x, y); c.rotate(a); c.strokeStyle = 'rgba(247,250,255,.75)'; c.lineWidth = l * .022; c.beginPath(); c.moveTo(l * .10, 0); c.quadraticCurveTo(l * .5, -l * .05, l * .86, 0); c.stroke(); c.restore(); };
  // пояса
  const band = (y, t, a = 1) => { c.globalAlpha = a; c.fillStyle = deep; c.fillRect(0, Y(y) - t / 2, w, t); c.globalAlpha = 1; };
  band(-.835, 15); band(-.795, 4); band(.405, 4); band(.445, 13); band(.70, 6);
  for (let i = 0; i < 40; i++) { const x = i / 40 * w; stroke(x, Y(.475), h * .095, h * .036, -Math.PI / 2, 1); }   // лепестки у шейки
  c.fillStyle = mid; for (let i = 0; i < 80; i++) { c.beginPath(); c.arc(i / 80 * w, Y(-.755), 4.4, 0, 7); c.fill(); }
  // ветви: три повтора по окружности
  for (let k = 0; k < 3; k++) {
    const X = (k + .50) / 3 * w, U = w / 3;
    const br = [[-.47, -.60], [-.30, -.40], [-.10, -.34], [.10, -.16], [.26, .02], [.42, .16]].map(([a, b]) => [X + a * U, Y(b)]);
    vein(br, 9); vein(br.map(([a, b]) => [a + 2, b + 3]), 3, pale);
    vein([[X - .10 * U, Y(-.34)], [X - .06 * U, Y(-.52)], [X + .06 * U, Y(-.62)], [X + .17 * U, Y(-.60)]], 5);
    vein([[X + .10 * U, Y(-.16)], [X + .02 * U, Y(.02)], [X - .10 * U, Y(.14)], [X - .22 * U, Y(.13)], [X - .25 * U, Y(.04)], [X - .19 * U, Y(.02)]], 4.5);
    leaf(X - .36 * U, Y(-.47), .20 * U, -2.35); leaf(X - .27 * U, Y(-.39), .21 * U, 1.05); leaf(X - .20 * U, Y(-.36), .19 * U, -1.9);
    leaf(X + .16 * U, Y(-.10), .21 * U, .62); leaf(X + .20 * U, Y(-.05), .20 * U, -2.0); leaf(X + .33 * U, Y(.09), .17 * U, .45); leaf(X + .42 * U, Y(.16), .15 * U, -1.1);
    leaf(X + .07 * U, Y(-.62), .13 * U, -.9); leaf(X - .11 * U, Y(.14), .14 * U, -1.7);
    flower(X - .02 * U, Y(-.24), .175 * U, .3); flower(X + .20 * U, Y(-.58), .110 * U, 1.0); flower(X - .33 * U, Y(-.62), .085 * U, .1);
    for (let i = 0; i < 7; i++) { const a = -2.4 + i * .34, x = X - .22 * U + Math.cos(a) * 34, y = Y(.13) + Math.sin(a) * 34; stroke(x, y, 30, 10, a, .8); }
  }
  c.globalAlpha = 1;
  for (let i = 0; i < 260; i++) { c.fillStyle = `rgba(20,48,127,${.05 + rnd() * .10})`; c.beginPath(); c.arc(rnd() * w, rnd() * h, rnd() * 1.6, 0, 7); c.fill(); }
  return cv;
}
function paintOrnament(w = 2048, h = 1152) {     // матовые снежинки и пояса на ёлочном стекле
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const c = cv.getContext('2d'), Y = y => (1 - (y + 1) / 1.86) * h, snow = '#f1f4f8', gold = '#ecca84'; c.lineCap = 'round';
  const flake = (x, y, r, a0, col = snow) => { c.strokeStyle = col; for (let i = 0; i < 6; i++) { c.save(); c.translate(x, y); c.rotate(a0 + i * Math.PI / 3); c.lineWidth = r * .075; c.beginPath(); c.moveTo(0, 0); c.lineTo(r, 0); c.stroke(); c.lineWidth = r * .060; for (const [q, l] of [[.38, .22], [.60, .30], [.80, .17]]) for (const s of [-1, 1]) { c.beginPath(); c.moveTo(r * q, 0); c.lineTo(r * (q + l * .62), s * r * l); c.stroke(); } c.restore(); } c.fillStyle = col; c.beginPath(); c.arc(x, y, r * .10, 0, 7); c.fill(); };
  const band = (y, t, col) => { c.fillStyle = col; c.fillRect(0, Y(y) - t / 2, w, t); }; band(-.80, 16, snow); band(-.755, 5, gold); band(.36, 5, gold); band(.40, 15, snow);
  for (let i = 0; i < 48; i++) { const x = (i + .5) / 48 * w; c.fillStyle = snow; c.beginPath(); c.moveTo(x - 15, Y(.425)); c.quadraticCurveTo(x, Y(.425) - (i % 2 ? 66 : 40), x + 15, Y(.425)); c.fill(); }
  for (let k = 0; k < 4; k++) { const X = (k + .5) / 4 * w; flake(X, Y(-.26), 150, .15 + k * .2); flake(X + w / 8, Y(-.02), 78, .4 + k); flake(X + w / 8, Y(-.52), 92, k * .7); flake(X - 118, Y(.10), 44, .3, gold); flake(X + 128, Y(-.60), 40, .1, gold); }
  let q = 5; const r = () => (q = (q * 16807) % 2147483647) / 2147483647; c.fillStyle = snow; for (let i = 0; i < 300; i++) { c.globalAlpha = .35 + .6 * r(); c.beginPath(); c.arc(r() * w, Y(-.72 + 1.04 * r()), 1.5 + r() * 4.2, 0, 7); c.fill(); } c.globalAlpha = 1; return cv;
}
function paintKhokhloma(w = 2048, h = 1152) {   // хохлома: золотые листья, рябина и травка по чёрному лаку
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const c = cv.getContext('2d'), Y = y => (1 - (y + 1) / 1.86) * h, gold = '#e9b04a', deepGold = '#b87a24', red = '#9a1609', dark = '#540a05';
  let seed = 23; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; c.lineCap = 'round'; c.lineJoin = 'round';
  const at = (x, y, a, f) => { c.save(); c.translate(x, y); c.rotate(a); f(); c.restore(); };
  const curl = (pts, wd, col = gold) => { c.strokeStyle = col; c.lineWidth = wd; c.beginPath(); c.moveTo(...pts[0]); for (let i = 1; i < pts.length - 1; i++) c.quadraticCurveTo(...pts[i], (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2); c.lineTo(...pts[pts.length - 1]); c.stroke(); };
  // травинка: один нажим кисти, тонкая в начале и в конце
  const blade = (x, y, l, wd, a, bend = .3, col = gold) => at(x, y, a, () => { c.fillStyle = col; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(l * .5, -l * bend - wd, l, -l * bend * .4); c.quadraticCurveTo(l * .5, -l * bend + wd, 0, 0); c.fill(); });
  // лист: золотой, с красной тенью у жилки и чёрными прорезями
  const leaf = (x, y, l, a, side = 1, body = gold, shade = red) => at(x, y, a, () => {
    c.scale(1, side); const path = () => { c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(l * .18, -l * .34, l * .62, -l * .36, l, -l * .06); c.bezierCurveTo(l * .74, l * .20, l * .26, l * .26, 0, 0); };
    path(); c.fillStyle = body; c.fill(); c.save(); path(); c.clip(); c.fillStyle = shade; c.beginPath(); c.moveTo(l * .10, 0); c.quadraticCurveTo(l * .5, -l * .10, l, -l * .06); c.bezierCurveTo(l * .70, l * .10, l * .34, l * .13, l * .10, 0); c.fill();
    c.strokeStyle = '#080504'; c.lineWidth = l * .020; for (let i = 1; i < 6; i++) { const q = i / 6.4 * l; c.beginPath(); c.moveTo(q, -l * .045); c.quadraticCurveTo(q + l * .08, -l * .15, q + l * .17, -l * .24); c.stroke(); }
    c.strokeStyle = gold; c.lineWidth = l * .014; for (let i = 1; i < 5; i++) { const q = i / 5.6 * l; c.beginPath(); c.moveTo(q, -l * .02); c.quadraticCurveTo(q + l * .08, l * .05, q + l * .13, l * .12); c.stroke(); } c.restore();
    c.strokeStyle = '#080504'; c.lineWidth = l * .024; c.beginPath(); c.moveTo(l * .02, 0); c.quadraticCurveTo(l * .5, -l * .10, l * .93, -l * .06); c.stroke();
  });
  const berry = (x, y, r) => { const g = c.createRadialGradient(x - r * .3, y - r * .35, r * .1, x, y, r); g.addColorStop(0, '#d8391c'); g.addColorStop(.45, red); g.addColorStop(1, dark); c.fillStyle = '#080504'; c.beginPath(); c.arc(x, y, r * 1.12, 0, 7); c.fill(); c.fillStyle = g; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); c.strokeStyle = gold; c.lineWidth = r * .13; c.beginPath(); c.arc(x, y, r * .66, 3.5, 4.9); c.stroke(); c.fillStyle = gold; for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(x + r * (.26 + .20 * Math.cos(i * 2.1)), y + r * (.34 + .20 * Math.sin(i * 2.1)), r * .08, 0, 7); c.fill(); } };
  const bunch = (x, y, r, a) => { const spots = [[0, 0], [1.05, .1], [-.95, .3], [.55, 1.0], [-.40, 1.15], [1.5, 1.05], [.2, 2.0], [1.1, 1.95]]; at(x, y, a, () => { c.strokeStyle = gold; c.lineWidth = r * .16; for (const [u, v] of spots) { c.beginPath(); c.moveTo(r * .2, -r * 2.4); c.quadraticCurveTo(r * u * 1.3, -r * .8, r * u * 1.75, r * v * 1.75); c.stroke(); } }); const cs = Math.cos(a), sn = Math.sin(a); for (const [u, v] of spots) berry(x + r * 1.75 * (u * cs - v * sn), y + r * 1.75 * (u * sn + v * cs), r); };
  const band = (y, t, col) => { c.fillStyle = col; c.fillRect(0, Y(y) - t / 2, w, t); };
  // пояса у горла и у донца
  band(.44, 20, gold); band(.408, 5, red); band(.475, 5, red); band(-.80, 20, gold); band(-.765, 5, red); band(-.835, 5, red);
  c.fillStyle = '#080504'; for (let i = 0; i < 64; i++) { c.beginPath(); c.arc((i + .5) / 64 * w, Y(-.80), 4.5, 0, 7); c.fill(); } for (let i = 0; i < 36; i++) { c.beginPath(); c.ellipse((i + .5) / 36 * w, Y(.44), 9, 4.5, 0, 0, 7); c.fill(); }
  for (let i = 0; i < 18; i++) { const x = (i + .5) / 18 * w; at(x, Y(.49), -Math.PI / 2, () => { for (const [l, q, col] of [[104, 34, gold], [66, 17, red]]) { c.fillStyle = col; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(l * .45, -q * 1.7, l, 0); c.quadraticCurveTo(l * .45, q * 1.7, 0, 0); c.fill(); } }); blade(x + w / 36, Y(.49), 60, 6, -Math.PI / 2, 0, gold); }
  for (let k = 0; k < 3; k++) {
    const X = (k + .5) / 3 * w, U = w / 3, P = (a, b) => [X + a * U, Y(b)];
    curl([P(-.50, -.50), P(-.36, -.66), P(-.18, -.54), P(-.06, -.28), P(.06, -.02), P(.24, .06), P(.40, -.10), P(.50, -.50)], 11); curl([P(-.08, -.32), P(-.16, -.06), P(-.30, .06), P(-.42, .02), P(-.44, -.10), P(-.37, -.14)], 8); curl([P(.04, -.06), P(.04, .14), P(-.06, .28), P(-.19, .27), P(-.21, .17), P(-.14, .14)], 8); curl([P(-.18, -.54), P(-.02, -.66), P(.14, -.69), P(.26, -.62), P(.23, -.53), P(.15, -.55)], 7);
    leaf(...P(-.07, -.34), .38 * U, -2.62, 1); leaf(...P(.0, -.14), .33 * U, -1.28, 1); leaf(...P(.20, .045), .30 * U, -.80, -1); leaf(...P(-.33, -.63), .24 * U, -2.0, 1); leaf(...P(-.12, -.10), .24 * U, -2.0, -1); leaf(...P(.40, -.10), .24 * U, 1.15, 1); leaf(...P(-.02, -.65), .22 * U, -.62, 1); leaf(...P(-.20, -.52), .17 * U, .95, -1, red, dark); leaf(...P(.36, -.05), .17 * U, -1.9, 1, red, dark); leaf(...P(-.40, .05), .15 * U, -1.1, 1, red, dark);
    bunch(...P(.17, -.27), 29, .10); bunch(...P(-.30, -.33), 19, .5); bunch(...P(.36, .24), 14, -.3);
    // травка вдоль стеблей
    for (const [a, b, r0, n] of [[-.24, -.60, -1.2, 5], [-.02, -.20, 2.7, 5], [.13, .01, -2.0, 5], [-.23, .02, -1.9, 5], [.33, -.02, -1.0, 5], [.08, -.67, 1.0, 4], [-.03, .22, -1.5, 5], [.46, -.35, 2.6, 5], [-.42, -.58, -2.0, 4]]) for (let i = 0; i < n; i++) blade(...P(a, b), 54 + 34 * rnd(), 7, r0 + (i - n / 2) * .36, .28 * (i % 2 ? 1 : -1), i % 3 === 2 ? red : gold);
    for (let i = 0; i < 26; i++) { const [x, y] = P(rnd() - .5, -.70 + 1.02 * rnd()); c.fillStyle = i % 3 ? deepGold : red; c.globalAlpha = .9; c.beginPath(); c.arc(x, y, 2.5 + 2.5 * rnd(), 0, 7); c.fill(); c.globalAlpha = 1; }
  }
  return cv;
}
const PAINTS = { '': paintPorcelain, snow: paintOrnament, khokhloma: paintKhokhloma };
function glyphAtlas(chars, font) {
  const s = 48, w = Math.round(s * .62), cv = document.createElement('canvas'); cv.width = w * chars.length; cv.height = s; const c = cv.getContext('2d');
  c.fillStyle = '#000'; c.fillRect(0, 0, cv.width, s); c.fillStyle = '#fff'; c.font = `600 ${s * .86}px ${font}`; c.textAlign = 'center'; c.textBaseline = 'middle';
  [...chars].forEach((ch, i) => c.fillText(ch, (i + .5) * w, s * .54)); return cv;
}

/* ---------- матрицы ---------- */
const matMul = (a, b) => { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; };
const rotX = a => { const c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, c, s, 0, -s, c]; }, rotY = a => { const c = Math.cos(a), s = Math.sin(a); return [c, 0, -s, 0, 1, 0, s, 0, c]; }, rotZ = a => { const c = Math.cos(a), s = Math.sin(a); return [c, s, 0, -s, c, 0, 0, 0, 1]; };
const m3 = (a, b) => { const o = new Array(9).fill(0); for (let c = 0; c < 3; c++) for (let r = 0; r < 3; r++) for (let k = 0; k < 3; k++) o[c * 3 + r] += a[k * 3 + r] * b[c * 3 + k]; return o; };
const ID3 = [1, 0, 0, 0, 1, 0, 0, 0, 1];
const gimbal = (i, T) => { const [x, z, v] = [[0, 0, .35], [1.05, .35, -.6], [-.5, 1.1, .95]][i], a = T * v; return m3(rotY(i ? a : 0), m3(rotX(x + (i ? 0 : Math.PI / 2)), m3(rotZ(z), rotY(a)))); };

const BASE = {                                  // общие значения; материал стиля меняет часть из них
  kind: 'glass', shape: 'pear', pane: 1, expo: .95, sat: .86, ambient: .55, key: '#fff3da', keyPow: 5.2, rim: '#ffe2ad', rimPow: 4.2, top: '#dfeeda', topPow: 1.1,
  tint: [1.9, .85, 2.9], fall: 2, scat: '#5f8a4a', scatPow: .10, seed: '#ffcf7a', seedPow: .022, metal: '#caa257', metalRough: .10,
  base: '#ffffff', base2: '#ffffff', mat: [.2, 0, 0, 0], mat2: [0, 0, 0, 1], shadow: 1, caustic: 1, halo: .55, mirror: 1, shine: .30, leaf: 1, stem: 1, floor: '#22392c', field: '#1a3026', fieldHi: '#5d7f63',
};

class Sculpture {
  constructor(canvas) {
    this.cv = canvas;
    const gl = this.gl = canvas.getContext('webgl2', { antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: 'default' });
    if (!gl) throw new Error('WebGL2 недоступен');
    this.par = gl.getExtension('KHR_parallel_shader_compile');
    this.programs = new Map(); this.meshes = new Map(); this.tex = new Map(); this.empty = gl.createVertexArray();
  }
  /* компиляция не блокирует окно: ready() проверяет готовность */
  program(key, vs, fs, attribs = ['aP', 'aN']) {
    let p = this.programs.get(key); if (p) return p;
    const gl = this.gl, id = gl.createProgram(), sh = [];
    for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(id, h); sh.push(h); }
    attribs.forEach((a, i) => gl.bindAttribLocation(id, i, a)); gl.linkProgram(id);
    p = { id, sh, u: null }; this.programs.set(key, p); return p;
  }
  ready(p) {
    const gl = this.gl; if (p.u) return true;
    if (this.par && !gl.getProgramParameter(p.id, this.par.COMPLETION_STATUS_KHR)) return false;
    if (!gl.getProgramParameter(p.id, gl.LINK_STATUS)) throw new Error('шейдер: ' + p.sh.map(h => gl.getShaderInfoLog(h)).join(' ') + gl.getProgramInfoLog(p.id));
    p.u = {}; for (let i = 0; i < gl.getProgramParameter(p.id, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(p.id, i); p.u[a.name] = gl.getUniformLocation(p.id, a.name); }
    return true;
  }
  mesh(key, make) {
    let m = this.meshes.get(key); if (m) return m;
    const gl = this.gl, d = make(), va = gl.createVertexArray(); gl.bindVertexArray(va);
    [d.P, d.N].forEach((a, i) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 0, 0); });
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(d.I), gl.STATIC_DRAW); gl.bindVertexArray(null);
    m = { va, n: d.I.length }; this.meshes.set(key, m); return m;
  }
  texture(key, make, mip) {
    let t = this.tex.get(key); if (t) return t; const gl = this.gl; t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, make()); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.tex.set(key, t); return t;
  }
  solid(def) { return this.program('solid:' + def, VS, SOLID.replace('#version 300 es', '#version 300 es\n' + def.split(' ').filter(Boolean).map(d => '#define ' + d).join('\n'))); }

  /* какие программы нужны материалу */
  needs(L) {
    const p = [this.program('back', TRI, BACK, [])];
    if (L.kind === 'glass') p.push(this.program('glass', VS, GLASS));
    if (L.kind === 'solid' || L.kind === 'ascii') p.push(this.solid(L.def || 'CAVITY'));
    if (L.kind === 'holo') p.push(this.program('holo', HVS, HFS, ['aA', 'aB'])); else p.push(this.solid('TWOSIDED BRUSHED'));
    if (L.kind === 'ascii') p.push(this.program('ascii', TRI, ASCII, []));
    if (L.snow) p.push(this.program('snow', SVS, SFS, ['aR']));
    if (L.kind !== 'ascii' && L.kind !== 'holo') p.push(this.program('copy', TRI, COPY, []));
    return p;
  }
  prepare(look) { const L = Object.assign({}, BASE, look); return this.needs(L).map(p => this.ready(p)).every(Boolean); }

  rings(shape) {                                // линии голограммы: кольца формы, лист, черенок и шкала проектора
    this._rings = this._rings || {}; if (this._rings[shape]) return this._rings[shape]; const D = [], I = [];
    const line = (pts, kind) => { const b = D.length / 8; pts.forEach((p, i) => { const last = i === pts.length - 1, q = last ? V.add(p, V.sub(p, pts[i - 1])) : pts[i + 1]; for (const s of [-1, 1]) D.push(...p, s, ...q, kind); }); for (let j = 0; j < pts.length - 1; j++) { const x = b + j * 2; I.push(x, x + 1, x + 2, x + 1, x + 3, x + 2); } };
    const ball = (cy, R) => { const p = []; for (let i = 0; i <= 160; i++) { const a = Math.PI * i / 160; p.push([R * Math.sin(a), cy - R * Math.cos(a)]); } return p; };
    const c = shape === 1 ? ball(-.16, .70) : shape === 2 ? ball(-.10, .36) : contour(), acc = [0], rows = shape === 2 ? 34 : shape ? 60 : 72, seg = 128; for (let i = 1; i < c.length; i++) acc.push(acc[i - 1] + Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1])); const tot = acc[acc.length - 1];
    for (let k = 1; k < rows; k++) { const s = k / rows * tot; let i = 1; while (acc[i] < s) i++; const f = (s - acc[i - 1]) / (acc[i] - acc[i - 1]), r = c[i - 1][0] + (c[i][0] - c[i - 1][0]) * f, y = c[i - 1][1] + (c[i][1] - c[i - 1][1]) * f, b = shape ? [0, 0] : bendAt(y), p = []; for (let j = 0; j <= seg; j++) { const a = j / seg * 2 * Math.PI; p.push([r * Math.cos(a) + b[0], y, r * Math.sin(a) + b[1]]); } line(p, 0); }
    if (!shape) {
    const L = leafMesh(), s1 = 73, at = (i, j) => { const k = (i * s1 + j) * 3; return [L.P[k], L.P[k + 1], L.P[k + 2]]; };
    for (const j of [0, 72, 36]) { const p = []; for (let i = 0; i <= 160; i += 4) p.push(at(i, j)); line(p, 1); }
    for (let i = 16; i <= 148; i += 12) for (const e of [-1, 1]) { const p = []; for (let q = 0; q <= 12; q++) p.push(at(clamp(Math.round(i + q * 1.6), 0, 160), 36 + e * q * 3)); line(p, 1); }
    const b = bendAt(.78); for (const o of [-1, 1]) { const p = []; for (let i = 0; i <= 24; i++) { const t = i / 24; p.push([b[0] + .02 * t + .16 * t * t + o * (.026 - .006 * Math.sin(t * 3.1)), .74 + .43 * t, b[1] - .02 * t - .05 * t * t]); } line(p, 1); }
    }
    const circle = (r, y) => { const p = []; for (let j = 0; j <= 160; j++) { const a = j / 160 * 2 * Math.PI; p.push([r * Math.cos(a), y, r * Math.sin(a)]); } line(p, 2); };
    circle(.90, FLOOR); circle(1.05, FLOOR); for (let i = 0; i < 120; i++) { const a = i / 120 * 2 * Math.PI, q = i % 10 ? (i % 5 ? .93 : .96) : 1.0; line([[.90 * Math.cos(a), FLOOR, .90 * Math.sin(a)], [q * Math.cos(a), FLOOR, q * Math.sin(a)]], 2); }
    return this._rings[shape] = this.raw(D, I, true);
  }
  hoops() {                                     // кольца голографического гироскопа
    if (this._hoops) return this._hoops; const D = [], I = [], R = [.93, .79, .655]; this._hoops = [];
    R.forEach((r, k) => { const D = [], I = []; for (const [dr, dy] of [[-.02, -.045], [.02, -.045], [-.02, .045], [.02, .045]]) { const b = D.length / 8; for (let j = 0; j <= 160; j++) { const a = j / 160 * 2 * Math.PI, q = (j + 1) / 160 * 2 * Math.PI; for (const s of [-1, 1]) D.push((r + dr) * Math.cos(a), dy, (r + dr) * Math.sin(a), s, (r + dr) * Math.cos(q), dy, (r + dr) * Math.sin(q), 1); } for (let j = 0; j < 160; j++) { const x = b + j * 2; I.push(x, x + 1, x + 2, x + 1, x + 3, x + 2); } }
      for (let j = 0; j < 72; j++) { const b = D.length / 8, a = j / 72 * 2 * Math.PI, c = Math.cos(a), z = Math.sin(a); for (const [y, e] of [[-.045, -.03], [-.03, -.015]]) for (const s of [-1, 1]) D.push((r + .02) * c, y, (r + .02) * z, s, (r + .02) * c, e, (r + .02) * z, 1); I.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); }
      this._hoops.push(this.raw(D, I, true)); });
    return this._hoops;
  }
  raw(D, I, pair) {
    const gl = this.gl, va = gl.createVertexArray(); gl.bindVertexArray(va); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(D), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, pair ? 32 : 0, 0); if (pair) { gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 32, 16); }
    if (I) { gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(I), gl.STATIC_DRAW); } gl.bindVertexArray(null); return { va, n: I ? I.length : D.length / 4 };
  }

  /* s: t — время; x, y, unit — место и масштаб в пикселях холста; yaw, pitch — поворот; level — голос 0..1; glow — яркость;
     spin — «мысль» 0..1; orbit, turn — накопленные углы косточек и колец; seeds — яркость каждой косточки; swing — качание игрушки */
  draw(look, s) {
    const gl = this.gl, L = Object.assign({}, BASE, look), w = this.cv.width, h = this.cv.height, dpr = s.dpr || 1;
    const pr = this.needs(L); if (!pr.every(p => this.ready(p))) return false;
    const dist = 6.4, cy = .08, unit = s.unit || h / 2.6, ox = ((s.x === undefined ? w / 2 : s.x) - w / 2) / unit, oy = (h / 2 - (s.y === undefined ? h / 2 : s.y)) / unit, t = s.t || 0, level = s.level || 0, spin = s.spin || 0;
    const orbit = s.orbit === undefined ? t * .25 : s.orbit, turn = s.turn === undefined ? t * .35 : s.turn, lamps = s.seeds || [1, 1, 1, 1, 1];
    let R = m3(rotX(s.pitch === undefined ? .06 : s.pitch), rotY(s.yaw === undefined ? .16 : s.yaw));
    if (L.hang) R = m3(R, rotZ((s.swing || 0)));
    const hang = L.hang ? 1 : 0, lift = L.float ? .10 + .03 * Math.sin(t * .9) : hang ? .02 : 0;
    const cam = [0, cy - lift, dist], rt = v => [R[0] * v[0] + R[1] * v[1] + R[2] * v[2], R[3] * v[0] + R[4] * v[1] + R[5] * v[2], R[6] * v[0] + R[7] * v[1] + R[8] * v[2]];
    const hw = w / 2 / unit, hh = h / 2 / unit, n = 1, fa = 20;   // сдвиг объектива: фигура сбоку окна не искажается
    const PV = matMul([dist / hw, 0, 0, 0, 0, dist / hh, 0, 0, -ox / hw, -oy / hh, (fa + n) / (n - fa), -1, 0, 0, 2 * fa * n / (n - fa), 0], [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, -(cy - lift), -dist, 1]);
    const shape = { pear: 0, sphere: 1, core: 2 }[L.shape], sy = [-.34, -.16, -.10][shape], sr = [1, 1.1, .62][shape], seeds = [];
    for (let i = 0; i < 5; i++) { const a = i / 5 * 2 * Math.PI + orbit, r = sr * (.17 + .02 * Math.sin(t * .9 + i * 1.7) + .10 * level + .06 * spin * Math.sin(t * 2.1 + i * 2.5)); seeds.push(r * Math.cos(a), sy + sr * (.035 * Math.sin(t * .7 + i * 2.1) + .05 * level * Math.sin(t * 6 + i * 2.4) + .11 * spin * Math.sin(t * 1.7 + i * 1.3)), r * Math.sin(a) * .92); }
    const g = (s.glow === undefined ? 1 : s.glow) * (1 + 1.6 * level), mean = lamps.reduce((a, b) => a + b, 0) / 5, sc = lin(L.seed).map(x => x * L.seedPow * g);
    const cols = { uSeedCol: sc, uField: lin(L.field), uFieldHi: lin(L.fieldHi).map(x => x * L.ambient), uKey: lin(L.key).map(x => x * L.keyPow), uRim: lin(L.rim).map(x => x * L.rimPow), uTop: lin(L.top).map(x => x * L.topPow), uFloor: lin(L.floor), uScat: lin(L.scat).map(x => x * L.scatPow), uTint: L.tint, uCam: rt([cam[0], cam[1], cam[2]]) };
    const use = (p, o = {}) => {
      gl.useProgram(p.id); const u = p.u;
      for (const k in cols) if (u[k]) gl.uniform3fv(u[k], cols[k]);
      const one = { uTime: t, uLevel: level, uGlow: g * mean, uExpo: L.expo, uSat: L.sat, uMirror: 0, uMirrorK: L.shine, uPane: L.pane, uFall: L.fall, uFloorAt: FLOOR, ...o.f };
      for (const k in one) if (u[k]) gl.uniform1f(u[k], one[k]);
      if (u.uShape) gl.uniform1i(u.uShape, shape); if (u['uSeed[0]']) gl.uniform3fv(u['uSeed[0]'], seeds); if (u['uSeedK[0]']) gl.uniform1fv(u['uSeedK[0]'], lamps); if (u.uRot) gl.uniformMatrix3fv(u.uRot, false, R); if (u.uPV) gl.uniformMatrix4fv(u.uPV, false, PV);
      if (u.uLoc) gl.uniformMatrix3fv(u.uLoc, false, o.loc || ID3); if (u.uOff) gl.uniform3fv(u.uOff, o.off || [0, 0, 0]);
      if (u.uBase) { gl.uniform3fv(u.uBase, lin(o.base || L.base)); gl.uniform3fv(u.uBase2, lin(o.base2 || L.base2)); gl.uniform4fv(u.uMat, o.mat || L.mat); gl.uniform4fv(u.uMat2, o.mat2 || L.mat2); }
      return u;
    };
    const put = m => { gl.bindVertexArray(m.va); gl.drawElements(gl.TRIANGLES, m.n, gl.UNSIGNED_INT, 0); };
    const foil = (L.def || '').includes('FOIL'), body = this.mesh('body' + shape + foil, () => foil && !shape ? foilMesh() : shape === 1 ? ballMesh(-.16, .70) : shape === 2 ? ballMesh(-.10, .36) : pearMesh());
    const main = L.kind === 'glass' ? pr[1] : null, solid = L.kind === 'solid' || L.kind === 'ascii' ? pr[1] : null;
    const metalP = L.kind === 'holo' ? null : this.solid('TWOSIDED BRUSHED'), metal = { base: L.metal, mat: [L.metalRough, 1, 0, 0], mat2: [0, 0, 0, 1] };
    const scene = (mirror) => {
      gl.enable(gl.CULL_FACE); gl.cullFace(mirror ? gl.FRONT : gl.BACK);
      if (main) { use(main, { f: { uMirror: mirror } }); put(body); }
      if (solid) { const u = use(solid, { f: { uMirror: mirror } }); if (u.uTex) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texture('paint' + (L.paint || ''), PAINTS[L.paint || ''], true)); gl.uniform1i(u.uTex, 0); } put(body); }
      gl.disable(gl.CULL_FACE);
      if (!metalP) return;
      const M = (m, o) => { use(metalP, { ...metal, f: { uMirror: mirror }, ...o }); put(m); };
      if (shape === 0) {
        if (L.stem) M(this.mesh('stem', stemMesh), L.stemMat || {});
        if (L.leaf) M(this.mesh('leaf', leafMesh), L.leafMat || {});
        if (L.hang) M(this.mesh('hook', hookMesh));
        if (L.ribbon) M(this.mesh('ribbon', ribbonMesh), L.ribbonMat || {});
      } else if (shape === 1) {
        M(this.mesh('stand', () => moved(join(ringMesh(.36, .045, .030), moved(ringMesh(.40, .02, .012), [0, -.05, 0])), [0, -.865, 0])));
      } else {
        const T = turn, k = 1 + .02 * level;
        [[.93, .030, .052], [.79, .024, .046], [.655, .020, .040]].forEach(([rr, a, b], i) => M(this.mesh('ring' + i, () => ringMesh(rr, a, b)), { loc: gimbal(i, T).map(x => x * k), off: [0, -.02, 0] }));
        M(this.mesh('stand2', () => moved(join(ringMesh(.26, .10, .020), moved(ringMesh(.12, .06, .035), [0, .04, 0])), [0, -.955, 0])));
      }
    };
    const back = (target) => {
      gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      const u = use(pr[0]); gl.uniform2f(u.uHalf, hw, hh); gl.uniform2f(u.uOrg, ox, oy); gl.uniform2f(u.uC, 0, sy + .04 - cy + lift); gl.uniform4f(u.uWall, ...lin(L.wall || L.fieldHi), L.wallPow === undefined ? .10 : L.wallPow);
      gl.uniform3fv(u.uPool, L.pool ? lin(L.pool) : (() => { const m = Math.max(...sc) || 1; return sc.map((x, i) => x / m * Math.exp(-L.tint[i] * .42)); })());
      gl.uniform4f(u.uGround, L.shadow * (hang ? .35 : L.float ? .55 : 1), L.caustic, L.halo, FLOOR - cy + lift - (L.float ? .16 : hang ? .12 : 0)); gl.bindVertexArray(this.empty); gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    if (L.kind === 'ascii') {
      const cw = Math.round((s.cell || 9) * dpr), ch = Math.round(cw / .62), gw = Math.max(8, Math.floor(w / cw)), gh = Math.max(8, Math.floor(h / ch)), fb = this.target('ascii', gw * 2, gh * 2, true);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb.ms); gl.viewport(0, 0, gw * 2, gh * 2); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); scene(0);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, fb.ms); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, fb.fb); gl.blitFramebuffer(0, 0, gw * 2, gh * 2, 0, 0, gw * 2, gh * 2, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); gl.bindTexture(gl.TEXTURE_2D, fb.tx); gl.generateMipmap(gl.TEXTURE_2D);
      const p = this.program('ascii', TRI, ASCII, []); gl.useProgram(p.id); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.texture('font', () => glyphAtlas(L.chars, L.font || 'monospace'))); gl.uniform1i(p.u.uFont, 1); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, fb.tx); gl.uniform1i(p.u.uPic, 0);
      gl.uniform2f(p.u.uGrid, gw, gh); gl.uniform3fv(p.u.uInk, lin(L.ink).map(x => Math.pow(x, 1 / 2.2))); gl.uniform1f(p.u.uCount, L.chars.length); gl.uniform1f(p.u.uGamma, L.gamma || 1); p.u.uTime && gl.uniform1f(p.u.uTime, t); gl.uniform1f(p.u.uGlow, (.62 + .42 * Math.min(g, 1.6)) * (.35 + .65 * mean));
      gl.bindVertexArray(this.empty); gl.drawArrays(gl.TRIANGLES, 0, 3); return true;
    }
    if (!s.bare) back();                         // bare — только фигура на прозрачном фоне (значок программы)
    if (L.kind === 'holo') {
      const p = pr[1]; gl.useProgram(p.id); const u = p.u; gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.uniformMatrix4fv(u.uPV, false, PV); gl.uniformMatrix3fv(u.uRot, false, R); gl.uniformMatrix3fv(u.uFix, false, m3(rotX(s.pitch === undefined ? .06 : s.pitch), rotY(-turn * .4))); gl.uniform2f(u.uPx, 2 / w, 2 / h); gl.uniform1f(u.uTime, t); gl.uniform1f(u.uLevel, level); gl.uniform1f(u.uW, .95 * dpr); gl.uniform3fv(u.uInk, lin(L.ink).map(x => Math.pow(x, 1 / 2.2))); gl.uniform1f(u.uGlow, (.42 + .62 * Math.min(g, 1.7)) * (.30 + .70 * mean));
      put(this.rings(shape));
      if (shape === 2) this.hoops().forEach((m, i) => { gl.uniformMatrix3fv(u.uRot, false, m3(R, gimbal(i, turn))); put(m); });
      return true;
    }
    if (L.mirror && !s.bare) { gl.enable(gl.DEPTH_TEST); scene(1); gl.clear(gl.DEPTH_BUFFER_BIT); }
    /* Фигуру рисуем вдвое крупнее и сводим: прожилки листа, черенок и блики без «лесенки» на обычном мониторе */
    const px = ox * unit + w / 2, py = oy * unit + h / 2, side = (hang ? 1.9 : 1.25) * unit, x0 = Math.max(0, Math.floor(px - side)), x1 = Math.min(w, Math.ceil(px + side)), y0 = Math.max(0, Math.floor(py - 1.5 * unit)), y1 = hang ? h : Math.min(h, Math.ceil(py + 1.6 * unit)), bw = x1 - x0, bh = y1 - y0;
    if (s.fine && bw > 8 && bh > 8 && bw * bh < 1.6e6) {
      const f = this.target('fine', bw * 2, bh * 2); gl.bindFramebuffer(gl.FRAMEBUFFER, f.ms); gl.viewport(-x0 * 2, -y0 * 2, w * 2, h * 2); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); scene(0);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, f.ms); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, f.fb); gl.blitFramebuffer(0, 0, bw * 2, bh * 2, 0, 0, bw * 2, bh * 2, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      const c = this.program('copy', TRI, COPY, []); gl.useProgram(c.id); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, f.tx); gl.uniform1i(c.u.uPic, 0); gl.uniform4f(c.u.uBox, x0, y0, 1 / bw, 1 / bh);
      gl.enable(gl.SCISSOR_TEST); gl.scissor(x0, y0, bw, bh); gl.bindVertexArray(this.empty); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.disable(gl.SCISSOR_TEST);
      if (L.snow) { gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.colorMask(false, false, false, false); scene(0); gl.colorMask(true, true, true, true); }      // снежинкам нужна глубина фигуры
    } else { gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); scene(0); }
    if (L.snow) {
      const p = this.program('snow', SVS, SFS, ['aR']); gl.useProgram(p.id); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.uniformMatrix4fv(p.u.uPV, false, PV); gl.uniform1f(p.u.uTime, t); p.u.uLevel && gl.uniform1f(p.u.uLevel, level); gl.uniform1f(p.u.uDpr, dpr * h / 640);
      if (!this._snow) { const D = []; let q = 7; const r = () => (q = (q * 16807) % 2147483647) / 2147483647; for (let i = 0; i < 120; i++)D.push((r() - .5) * 2.7, r() * 3.3, (r() - .5) * 2.8, r()); this._snow = this.raw(D); }
      gl.bindVertexArray(this._snow.va); gl.drawArrays(gl.POINTS, 0, this._snow.n); gl.depthMask(true);
    }
    return true;
  }
  target(key, w, h, mip) {                       // сглаженный кадр в памяти и текстура, в которую он сводится
    this._rt = this._rt || {}; let r = this._rt[key]; if (r && r.w === w && r.h === h) return r; const gl = this.gl;
    if (r) { gl.deleteFramebuffer(r.ms); gl.deleteFramebuffer(r.fb); gl.deleteTexture(r.tx); r.rb.forEach(x => gl.deleteRenderbuffer(x)); }
    const ms = gl.createFramebuffer(), c = gl.createRenderbuffer(), d = gl.createRenderbuffer(), fb = gl.createFramebuffer(), tx = gl.createTexture(); gl.bindFramebuffer(gl.FRAMEBUFFER, ms);
    gl.bindRenderbuffer(gl.RENDERBUFFER, c); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, 4, gl.RGBA8, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, c);
    gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, 4, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d);
    gl.bindTexture(gl.TEXTURE_2D, tx); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tx, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return this._rt[key] = { w, h, ms, fb, tx, rb: [c, d] };
  }
}
export { Sculpture };
