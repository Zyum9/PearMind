/* Коллекция стилей. ui — цвета и шрифты окна, look — материал фигуры (см. sculpture.js).
   Цвета можно заменить в assets/theme/theme.json. */
const FACE = '"Commissioner", "Segoe UI", system-ui, sans-serif';
const SYS = '"Segoe UI Variable Text", "Segoe UI", "Commissioner", system-ui, sans-serif';
const MONO = '"Martian Mono", "Cascadia Mono", Consolas, monospace';
const HUD = '"Science Gothic", "Bahnschrift", "Segoe UI", sans-serif';

export const STYLES = {
  // бутылочное стекло и латунь
  green: {
    ui: { field: '#1a3026', raised: '#223c30', raised2: '#2b4839', ink: '#f2ebdb', muted: '#adbbaa', accent: '#dcb76e', onAccent: '#1b2a1f', danger: '#f2a48c', ok: '#bfdc94', warn: '#ecca84', dark: true, face: FACE, flare: 100, h1: 330, wdth: 100 },
    look: { field: '#1a3026', fieldHi: '#5d7f63', floor: '#22392c', tint: [2.3, 1.05, 3.3], scatPow: .05, idle: .52 },
  },
  // голограмма
  jarvis: {
    ui: { field: '#0d2238', raised: '#15304c', raised2: '#1c3c5d', ink: '#e4f2ff', muted: '#93b4d0', accent: '#ffb65c', onAccent: '#26180a', danger: '#ff9f8c', ok: '#9fe6c9', warn: '#ffcf8a', dark: true, face: FACE, disp: HUD, flare: 0, h1: 260, wdth: 112 },
    look: { kind: 'holo', field: '#0d2238', fieldHi: '#5f8fb8', floor: '#0f2842', ink: '#cfeaff', seed: '#8fd0ff', seedPow: .03, halo: 1.1, caustic: .35, pool: '#4f9fd8', shadow: 0, mirror: 0, idle: .8 },
  },
  // матовая эмаль; цвета зависят от темы Windows
  win11: {
    ui: { field: '#202226', raised: '#2b2d32', raised2: '#373a40', ink: '#ffffff', muted: '#b4b8c0', accent: '#60cdff', onAccent: '#04212e', danger: '#ff99a4', ok: '#6ccb5f', warn: '#fce100', dark: true, face: SYS, flare: 0, h1: 600, wdth: 100 },
    light: { field: '#eef1f6', raised: '#ffffff', raised2: '#e4e9f1', ink: '#1a1a1a', muted: '#5a626e', accent: '#0067c0', onAccent: '#ffffff', danger: '#c42b1c', ok: '#0f7b0f', warn: '#8a5200', dark: false },
    look: { kind: 'solid', def: 'CAVITY', field: '#202226', fieldHi: '#7f8a99', floor: '#25272c', base: '#2f8fe0', mat: [.46, 0, .10, .5], mat2: [0, 0, 0, 1.05], key: '#ffffff', keyPow: 3.4, rim: '#cfe6ff', rimPow: 3.4, top: '#ffffff', topPow: 1, seed: '#9fd4ff', seedPow: .10, metal: '#e9eef5', metalRough: .30, leafMat: { base: '#7fd1a0', mat: [.46, 0, .1, 0] }, stemMat: { base: '#26415c', mat: [.5, 0, .1, 0] }, pane: 0, sat: 1, expo: .85, caustic: .4, pool: '#3f7fc0', shine: .16, idle: .55 },
    lookLight: { field: '#eef1f6', fieldHi: '#ffffff', ambient: .5, floor: '#c9d2e0', shadow: .6, halo: 0, caustic: 0, expo: .82, wallPow: .05 },
  },
  // жемчуг на бархате
  aurora: {
    ui: { field: '#2a2c47', raised: '#363959', raised2: '#42456a', ink: '#f6f0ee', muted: '#b9b9d2', accent: '#f0cfc2', onAccent: '#2c2238', danger: '#ffa9a0', ok: '#bfe6cf', warn: '#f5d79c', dark: true, face: FACE, flare: 55, h1: 270, wdth: 100 },
    look: { kind: 'solid', def: 'CAVITY PEARL', field: '#2a2c47', fieldHi: '#9a9ccb', ambient: .42, floor: '#30324f', base: '#ece2dc', mat: [.34, 0, .60, .30], mat2: [.75, 0, 0, .80], key: '#fff4ea', keyPow: 3, rim: '#dfe4ff', rimPow: 3.4, top: '#ece9ff', topPow: .7, seed: '#ffd2bd', seedPow: .13, metal: '#e2dcd4', metalRough: .12, pane: 0, expo: .82, sat: 1, caustic: .5, pool: '#8f8cc0', shine: .13, idle: .5 },
  },
  // янтарный люминофор
  terminal: {
    ui: { field: '#17110a', raised: '#241b10', raised2: '#312516', ink: '#ffd896', muted: '#c39a5a', accent: '#ffb648', onAccent: '#1c1206', danger: '#ff8f66', ok: '#cfe07a', warn: '#ffe08a', dark: true, face: MONO, flare: 0, h1: 400, wdth: 88 },
    look: { kind: 'ascii', def: 'CAVITY', field: '#17110a', fieldHi: '#8a7a58', ambient: .30, floor: '#0c0905', base: '#8d8a82', mat: [.30, 0, .9, .35], mat2: [0, 0, 0, .85], key: '#ffffff', keyPow: 3, rim: '#ffffff', rimPow: 3.4, top: '#ffffff', topPow: .35, seed: '#ffffff', seedPow: .06, metal: '#b8b4a8', metalRough: .3, ink: '#ffb648', chars: ' .,:;~=+icoxPX8#@', font: '"Martian Mono", monospace', mirror: 0, sat: 0, expo: .80, gamma: 1.05, pane: 0, idle: .6 },
  },
  // кобальт под глазурью
  porcelain: {
    ui: { field: '#dfe6f1', raised: '#f7f9fc', raised2: '#cfd9ea', ink: '#14234f', muted: '#4c5c86', accent: '#1f419c', onAccent: '#f4f7fd', danger: '#a32a22', ok: '#1c6b46', warn: '#855000', dark: false, face: FACE, flare: 100, h1: 430, wdth: 100 },
    look: { kind: 'solid', def: 'CAVITY PAINT', field: '#dfe6f1', fieldHi: '#ffffff', ambient: .46, floor: '#b9c5da', base: '#f3f5f7', mat: [.30, 0, 1, .30], mat2: [0, 0, 0, .74], key: '#ffffff', keyPow: 3.6, rim: '#e4edff', rimPow: 3.2, top: '#ffffff', topPow: .7, seed: '#ffcf8f', seedPow: .12, metal: '#c99a48', metalRough: .10, expo: .86, sat: 1.05, halo: 0, caustic: 0, shadow: .72, pane: 1, wallPow: .06, idle: .45 },
  },
  // вулканическое стекло на светлом камне
  eclipse: {
    ui: { field: '#b7b3ab', raised: '#cbc8c1', raised2: '#bab6ae', ink: '#171412', muted: '#45403a', accent: '#171412', onAccent: '#f3ede4', danger: '#7d1a0c', ok: '#1f4b29', warn: '#5f3500', dark: false, face: FACE, flare: 0, h1: 720, wdth: 100 },
    look: { field: '#b7b3ab', fieldHi: '#f2efe8', ambient: .50, floor: '#8f8b83', tint: [7.5, 8.6, 9.6], fall: 2.6, scat: '#1a1614', scatPow: .05, key: '#ffffff', keyPow: 7.5, rim: '#ffffff', rimPow: 6.5, top: '#ffffff', topPow: 1.8, seed: '#ff7a33', seedPow: .055, metal: '#3a3531', metalRough: .16, expo: .92, sat: 1, halo: 0, caustic: 0, shadow: 1.2, pane: 0, wallPow: .07, idle: .75 },
  },
  // тёплая смола на сливовом
  synthwave: {
    ui: { field: '#35202c', raised: '#442b38', raised2: '#533645', ink: '#fbe9dc', muted: '#c9a9a4', accent: '#f0a869', onAccent: '#2d1711', danger: '#ff9d92', ok: '#cfdd9a', warn: '#f5cf87', dark: true, face: FACE, flare: 100, h1: 280, wdth: 100 },
    look: { field: '#35202c', fieldHi: '#9a6a5c', floor: '#3a2329', tint: [.62, 1.95, 5], fall: 1.7, scat: '#b0622a', scatPow: .08, seed: '#ffd9a0', seedPow: .026, top: '#ffd9c0', rim: '#ffd0a0', metal: '#b98a5a', sat: .9, idle: .5 },
  },
  // ёлочная игрушка
  christmas: {
    ui: { field: '#4a1119', raised: '#5d1a24', raised2: '#6e2430', ink: '#fdeee2', muted: '#dcaea6', accent: '#e6bb6c', onAccent: '#33140f', danger: '#ffb3a3', ok: '#b5dd9d', warn: '#f3d28c', dark: true, face: FACE, flare: 100, h1: 340, wdth: 100 },
    look: { kind: 'solid', def: 'CAVITY PAINT MIRRORGLASS', paint: 'snow', hang: 1, snow: 1, field: '#4a1119', fieldHi: '#b5545a', floor: '#40101a', base: '#1f8a50', mat: [.06, .80, 1, 0], mat2: [0, 0, 0, 2.2], key: '#fff1dc', keyPow: 5, rim: '#ffd9a8', rimPow: 4.6, top: '#ffe6dc', topPow: 1.2, seed: '#ffd08a', seedPow: .03, metal: '#dcae5c', metalRough: .10, mirror: 0, sat: .95, caustic: 0, halo: .7, pane: 1, wallPow: .07, idle: .7 },
  },
  // хохлома: чёрный лак, рябина и золотой лист
  khokhloma: {
    ui: { field: '#20130f', raised: '#2f1d17', raised2: '#3d271e', ink: '#fbead0', muted: '#c9a888', accent: '#e9b04a', onAccent: '#24130a', danger: '#ff9a80', ok: '#c3d68a', warn: '#f2cf7c', dark: true, face: FACE, flare: 100, h1: 350, wdth: 100 },
    look: { kind: 'solid', def: 'CAVITY PAINT GILT', paint: 'khokhloma', field: '#20130f', fieldHi: '#8a5a44', ambient: .50, floor: '#2a1712', base: '#120b09', mat: [.42, 0, 1, .10], mat2: [0, 0, 0, 1], key: '#fff0dc', keyPow: 4.6, rim: '#ffd9a8', rimPow: 4.4, top: '#ffe6d0', topPow: 1.1, seed: '#ffb45e', seedPow: .05, metal: '#d9a441', metalRough: .12, pane: 1, sat: .96, expo: .95, halo: .5, caustic: .3, pool: '#a8652c', shine: .28, idle: .5 },
  },
  // селадон: серо-зелёная глазурь в сетке трещин, швы золотом
  celadon: {
    ui: { field: '#d3dad0', raised: '#ecf0e9', raised2: '#c2ccc0', ink: '#1f2f2a', muted: '#4d5f57', accent: '#2f5e50', onAccent: '#f3f7f1', danger: '#96281d', ok: '#23603a', warn: '#744600', dark: false, face: FACE, flare: 40, h1: 340, wdth: 100 },
    look: { kind: 'solid', def: 'CAVITY BUMP CRACKLE', field: '#d3dad0', fieldHi: '#fbfdf7', ambient: .46, floor: '#aab5a8', base: '#899882', base2: '#564a36', mat: [.34, 0, 1, .16], mat2: [0, 0, 0, .86], key: '#ffffff', keyPow: 3.8, rim: '#eef6ee', rimPow: 3.4, top: '#ffffff', topPow: .8, seed: '#ffdc9a', seedPow: .10, metal: '#c99a48', metalRough: .14, expo: .86, sat: 1, halo: 0, caustic: 0, shadow: .78, pane: 1, wallPow: .06, idle: .45 },
  },
  // малахит: ленточный камень и латунь
  malachite: {
    ui: { field: '#121a1c', raised: '#1c2729', raised2: '#263437', ink: '#e8f3ec', muted: '#9bb3a9', accent: '#74d0a2', onAccent: '#08231a', danger: '#ff9d8c', ok: '#b7dc8c', warn: '#eccb7c', dark: true, face: FACE, flare: 70, h1: 300, wdth: 100 },
    look: { kind: 'solid', def: 'CAVITY BUMP BANDS', field: '#121a1c', fieldHi: '#6b858a', ambient: .48, floor: '#172123', base: '#0d6748', base2: '#02241a', mat: [.26, 0, 1, .10], mat2: [0, 0, 0, 1.1], key: '#fffaf0', keyPow: 4.6, rim: '#ffeed0', rimPow: 4, top: '#eaf6f2', topPow: 1, seed: '#ffd79a', seedPow: .05, metal: '#caa257', metalRough: .11, pane: 1, sat: .95, expo: .95, halo: .35, caustic: .25, pool: '#2f7a5c', shine: .28, idle: .5 },
  },
  // очаг: точёный орех под лампой
  hearth: {
    ui: { field: '#1c1612', raised: '#2a211b', raised2: '#372c24', ink: '#f6ead8', muted: '#bda891', accent: '#f0a868', onAccent: '#28160a', danger: '#ff9a86', ok: '#c2d392', warn: '#f2cd84', dark: true, face: FACE, flare: 30, h1: 380, wdth: 100 },
    look: { kind: 'solid', def: 'CAVITY BUMP GRAIN', field: '#1c1612', fieldHi: '#7d5c43', ambient: .50, floor: '#261c15', base: '#694a38', base2: '#24150e', mat: [.40, 0, .42, .16], mat2: [0, 0, 0, 1.05], key: '#ffe2ba', keyPow: 4.8, rim: '#ffc58a', rimPow: 3.8, top: '#ffdcb8', topPow: .9, seed: '#ffb266', seedPow: .06, metal: '#b98a55', metalRough: .20, pane: 0, sat: .98, expo: .95, halo: .7, caustic: .3, pool: '#a86a38', shine: .16, wallPow: .12, idle: .55 },
  },
  // лён: небелёная глина с отпечатком ткани
  linen: {
    ui: { field: '#ece5d8', raised: '#faf6ee', raised2: '#ddd4c4', ink: '#2c2a22', muted: '#625c4d', accent: '#53664a', onAccent: '#fbf8f0', danger: '#99261c', ok: '#336339', warn: '#8a4b32', dark: false, face: FACE, flare: 0, h1: 360, wdth: 100 },
    look: { kind: 'solid', def: 'CAVITY BUMP WEAVE', field: '#ece5d8', fieldHi: '#fffdf6', ambient: .48, floor: '#c9bda9', base: '#d5c4a8', base2: '#7d6244', mat: [.86, 0, 0, .10], mat2: [0, 0, 0, .90], key: '#fffaf0', keyPow: 3.8, rim: '#fff0dc', rimPow: 2.8, top: '#ffffff', topPow: .6, seed: '#ffd9a0', seedPow: .08, metal: '#8a4b32', leafMat: { base: '#53664a', mat: [.62, 0, .12, 0], mat2: [0, 0, 0, .95] }, stemMat: { base: '#7a3f29', mat: [.7, 0, 0, 0] }, expo: .81, sat: 1, halo: 0, caustic: 0, shadow: .74, mirror: 0, pane: 0, wallPow: .06, idle: .45 },
  },
  // шар из фольги: 22 декабря
  birthday: {
    ui: { field: '#f1d3cd', raised: '#fbece8', raised2: '#efd3cc', ink: '#43161f', muted: '#83505a', accent: '#b52d58', onAccent: '#fff3f0', danger: '#9e1f1f', ok: '#2f6b3c', warn: '#7e4a00', dark: false, face: FACE, flare: 100, h1: 480, wdth: 100 },
    look: { kind: 'solid', def: 'FOIL TWOSIDED', float: 1, ribbon: 1, field: '#f1d3cd', fieldHi: '#fff4ef', ambient: .50, floor: '#c98f86', base: '#f2b84c', mat: [.07, 1, 0, 0], mat2: [0, 0, 0, 1], key: '#ffffff', keyPow: 6, rim: '#fff0dc', rimPow: 5, top: '#ffffff', topPow: 1.6, metal: '#f2b84c', ribbonMat: { base: '#c0315e', mat: [.35, 0, .6, 0] }, mirror: 0, sat: 1.02, halo: 0, caustic: 0, shadow: .8, pane: 0, leaf: 0, stem: 0, wallPow: .05, idle: .6 },
  },
};
export const ORDER = ['green', 'eclipse', 'aurora', 'khokhloma', 'celadon', 'jarvis', 'malachite', 'linen', 'synthwave', 'porcelain', 'hearth', 'christmas', 'terminal', 'win11'];

/* Стиль с учётом светлой или тёмной Windows и пользовательских цветов */
export function resolve(id, { light = false, custom = null } = {}) {
  const s = STYLES[id] || STYLES.green, bright = id === 'win11' && light;
  const ui = Object.assign({}, s.ui, bright ? s.light : null), look = Object.assign({}, s.look, bright ? s.lookLight : null);
  const c = custom && custom.colors;
  if (c) { for (const k in c) ui[k === 'on-accent' ? 'onAccent' : k] = c[k]; if (c.field) { look.field = c.field; const n = parseInt(c.field.slice(1), 16); ui.dark = (.2126 * (n >> 16) + .7152 * (n >> 8 & 255) + .0722 * (n & 255)) < 128; } }
  if (custom && custom.font) { ui.face = `"${custom.font.replace(/["\\]/g, '')}", ${ui.face}`; ui.disp = null; }
  ui.disp = ui.disp || ui.face;
  const axes = (f, flare, w) => f.startsWith('"Commissioner"') ? `"FLAR" ${flare}, "VOLM" ${flare}` : f.startsWith(MONO.slice(0, 14)) || f.startsWith(HUD.slice(0, 14)) ? `"wdth" ${w}` : 'normal';
  ui.fvs = axes(ui.face, 0, ui.face === MONO ? ui.wdth : 100); ui.fvsD = axes(ui.disp, ui.flare, ui.wdth);
  return { id, ui, look };
}
