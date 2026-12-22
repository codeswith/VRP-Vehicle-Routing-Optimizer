/** Validated categorical palette (8 slots, fixed order) + chart chrome. Dark values are separate steps, not a flip. */
export const CAT_LIGHT = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
export const CAT_DARK = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];

export interface Ink {
  cat: string[]; surface: string; text: string; muted: string; grid: string; axis: string;
  before: string; after: string; good: string; bad: string; warn: string; depot: string; supplier: string;
}
export const INK: Record<'light' | 'dark', Ink> = {
  light: {
    cat: CAT_LIGHT, surface: '#ffffff', text: '#191919', muted: '#666666', grid: '#e7e7e7', axis: '#c2c2c2',
    before: '#9a9a9a', after: '#257de0', good: '#006c10', bad: '#dc3c3d', warn: '#b86e00', depot: '#191919', supplier: '#6a4ce2',
  },
  dark: {
    cat: CAT_DARK, surface: '#191919', text: '#efefef', muted: '#9c9c9c', grid: '#303030', axis: '#474747',
    before: '#7a7a7a', after: '#338ced', good: '#53c556', bad: '#eb6263', warn: '#fbb315', depot: '#efefef', supplier: '#9887ef',
  },
};

/** Route colour: first 8 routes get distinct hues; beyond that hues repeat (the map pairs colour with a dash
 *  pattern and route labels so identity never relies on colour alone). */
export const routeColor = (cat: string[], i: number) => cat[i % cat.length];
