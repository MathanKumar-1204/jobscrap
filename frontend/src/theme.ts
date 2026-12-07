export const colors = {
  bg: '#F5F3EE',
  surface: '#FFFFFF',
  ink: '#16181D',
  muted: '#6B6F76',
  line: '#E4E1D9',
  accent: '#0F6E5A',
  accentSoft: '#DCEFE9',
  warn: '#B4462B',
  warnSoft: '#F8E3DC',
  gold: '#9A6B12',
  goldSoft: '#F6EBD3',
  blueSoft: '#E3EAF6',
  blue: '#2C4F86',
};

export const radius = { sm: 8, md: 12, lg: 18 };

export const font = {
  title: { fontSize: 26, fontWeight: '800' as const, color: colors.ink, letterSpacing: -0.5 },
  h2: { fontSize: 17, fontWeight: '700' as const, color: colors.ink },
  body: { fontSize: 14, color: colors.ink },
  small: { fontSize: 12, color: colors.muted },
  label: { fontSize: 11, fontWeight: '700' as const, color: colors.muted, letterSpacing: 0.8, textTransform: 'uppercase' as const },
};
