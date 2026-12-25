// Card pictures, drawn as SVG on a 100 x 100 grid.
const PICTURES = (() => {
  const RED = '#d8492f', INK = '#17302c', SKIN = '#b97f58', TEAL = '#2b7a6f', SUN = '#efbd45', GRAY = '#b9c4c0';
  const line = (d, w = 7, c = INK) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const person = (x, y, s, c) => `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-13 62V22a13 13 0 0 1 26 0v40z" fill="${c}"/><circle cy="-6" r="12" fill="${SKIN}"/></g>`;
  const car = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-30 12v-14h9l8-13h22l10 13h11v14z" fill="${SUN}"/><path d="M-9-10h9v8h-14zM4-10h4l6 8H4z" fill="#fff"/><circle cx="-16" cy="13" r="7" fill="${INK}"/><circle cx="16" cy="13" r="7" fill="${INK}"/></g>`;
  const hand = `<g fill="${RED}"><rect x="28" y="20" width="10" height="42" rx="5"/><rect x="40" y="11" width="10" height="50" rx="5"/><rect x="52" y="13" width="10" height="48" rx="5"/><rect x="63" y="23" width="10" height="38" rx="5"/><path d="M28 50h45v20l-8 12v12H37V82l-9-12z"/></g>${line('M85 45 68 68', 10, RED)}`;
  const p = {
    feet: `<path d="M6 60h88v10H6z" fill="${GRAY}"/><path d="M28 24c10 0 12 9 10 20l-2 12H22l-3-14c-2-10 1-18 9-18zM66 24c-10 0-12 9-10 20l2 12h14l3-14c2-10-1-18-9-18z" fill="${TEAL}"/>${line('M8 84h84', 5, SUN)}`,
    hand,
    left: car(66, 30, .9) + line('M82 72H20M38 54 18 72l20 18', 9, TEAL),
    right: car(34, 30, .9) + line('M18 72h62M62 54l20 18-20 18', 9, TEAL),
    turn: car(34, 26, .9) + line('M18 60h34q22 0 22 22v4M60 74l14 14 14-14', 9, TEAL),
    together: person(35, 32, .95, TEAL) + person(68, 50, .65, SUN) + line('M46 66 60 72', 6, SKIN),
    ear: `<path d="M34 62c-14-10-14-44 14-46 24-1 30 26 16 40-7 7-7 10-9 18-3 12-19 12-21 0z" fill="${SKIN}"/>${line('M42 40c0-14 20-13 17 2-2 8-10 6-10 15', 5)}${line('M84 28q10 18 0 36', 6, TEAL)}`,
    look: `<path d="M6 50q44-46 88 0-44 46-88 0z" fill="#fff" stroke="${INK}" stroke-width="6"/><circle cx="50" cy="50" r="16" fill="${TEAL}"/><circle cx="50" cy="50" r="7" fill="${INK}"/>`,
    far: person(20, 40, .75, SUN) + line('M36 60h30', 5, GRAY) + car(76, 60, .6),
    breath: `<circle cx="50" cy="50" r="42" fill="#d3e6e1"/><circle cx="50" cy="50" r="28" fill="#8fbfb5"/><circle cx="50" cy="50" r="14" fill="${TEAL}"/>`,
    line: person(20, 34, .72, TEAL) + person(48, 34, .72, GRAY) + person(76, 34, .72, SUN),
    person: person(34, 30, .95, GRAY) + person(72, 46, .7, SUN),
    snack: `<path d="M8 74h84v12H8z" fill="#9a6b43"/><path d="M34 26h32l-3 8 3 32-3 8H37l-3-8 3-32z" fill="${SUN}"/><circle cx="50" cy="50" r="10" fill="${TEAL}"/>`,
    talk: `<path d="M12 18h76v46H48L30 82V64H12z" fill="${TEAL}"/>${line('M34 42l11 11 21-23', 7, '#fff')}`,
    yes: line('M18 54l22 22 42-50', 13, TEAL),
    no: line('M24 24l52 52M76 24 24 76', 13, INK),
    train: `<rect x="8" y="26" width="84" height="40" rx="8" fill="${GRAY}"/><path d="M18 34h14v14H18zM43 34h14v14H43zM68 34h14v14H68z" fill="${INK}"/><path d="M8 54h84v5H8z" fill="${TEAL}"/>${line('M4 76h92', 6)}`,
    truck: `<path d="M8 32h50v36H8zM60 40h18l14 14v14H60z" fill="${RED}"/><path d="M67 46h9l8 9H67z" fill="#fff"/><circle cx="26" cy="72" r="9" fill="${INK}"/><circle cx="74" cy="72" r="9" fill="${INK}"/>`,
    dog: `<path d="M20 44h44l6-20 8 10 14 4-4 10-14 4v32H66V66H36v18H26V60z" fill="#9a6b43"/><circle cx="78" cy="36" r="2.5" fill="${INK}"/>`,
    ears: `<circle cx="50" cy="52" r="26" fill="${SKIN}"/>${line('M22 90 24 54M78 90 76 54', 13, TEAL)}<circle cx="24" cy="50" r="10" fill="${SKIN}" stroke="${INK}" stroke-width="3"/><circle cx="76" cy="50" r="10" fill="${SKIN}" stroke="${INK}" stroke-width="3"/>`,
    headphones: `${line('M20 60V50a30 30 0 0 1 60 0v10', 8)}<rect x="12" y="54" width="18" height="30" rx="8" fill="${TEAL}"/><rect x="70" y="54" width="18" height="30" rx="8" fill="${TEAL}"/>`,
    wave: hand.replaceAll(RED, SKIN),
    more: `<circle cx="50" cy="50" r="38" fill="none" stroke="${INK}" stroke-width="7"/>${line('M50 28v24l16 10', 7)}`
  };
  return name => `<svg viewBox="0 0 100 100" aria-hidden="true">${p[name]}</svg>`;
})();
