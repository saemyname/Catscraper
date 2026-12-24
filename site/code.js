// A cat as eight digits, one per choice. Saved cats depend on this order: add new choices at the END of a list, never remove or reorder.
export const FIELDS = {
  coat: ['cheese', 'mackerel', 'black', 'grey', 'white'], pattern: ['tabby', 'solid', 'tuxedo', 'calico'], build: ['slim', 'mid', 'fat'],
  eye: [6, 1, 3, 5, 8], eyeColor: ['gold', 'copper', 'green', 'blue', 'odd'],
  top: ['bowl', 'hammock', 'basket', 'shelf'], mid: ['bowl', 'hammock', 'basket', 'shelf'], floor: ['house', 'tunnel', 'cabin', 'cushion']
};
const F = Object.entries(FIELDS);
export const encode = d => F.map(([k, v]) => v.indexOf(d[k])).join('');
export const valid = s => typeof s === 'string' && s.length === F.length && F.every(([, v], i) => /\d/.test(s[i]) && +s[i] < v.length);
export const decode = s => Object.fromEntries(F.map(([k, v], i) => [k, v[+s[i]]]));
