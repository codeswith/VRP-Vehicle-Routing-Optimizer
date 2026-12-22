'use client';
import MuiStack, { type StackProps } from '@mui/material/Stack';

/* MUI v9 removed Stack's system props (alignItems, justifyContent, flexWrap...). This wrapper keeps the
   familiar API by folding them into `sx`. */
type Extra = { alignItems?: any; justifyContent?: any; flexWrap?: any; gap?: any };
export default function Stack({ alignItems, justifyContent, flexWrap, gap, sx, ...rest }: StackProps & Extra) {
  const own: Record<string, unknown> = {};
  if (alignItems !== undefined) own.alignItems = alignItems;
  if (justifyContent !== undefined) own.justifyContent = justifyContent;
  if (flexWrap !== undefined) own.flexWrap = flexWrap;
  if (gap !== undefined) own.gap = gap;
  return <MuiStack {...rest} sx={[own, ...(Array.isArray(sx) ? sx : sx ? [sx] : [])] as any} />;
}
