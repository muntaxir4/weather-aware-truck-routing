import Box from '@mui/material/Box'
import ButtonBase from '@mui/material/ButtonBase'
import LinearProgress from '@mui/material/LinearProgress'
import SwipeableDrawer from '@mui/material/SwipeableDrawer'
import Typography from '@mui/material/Typography'
import { alpha } from '@mui/material'

/** Height of the strip that stays visible at the bottom when the sheet is closed. */
export const SHEET_PEEK_PX = 64

// MUI's guidance: iOS has its own swipe-back gesture and a slower backdrop transition.
const iOS = typeof navigator !== 'undefined' && /iPad|iPhone|iPod/.test(navigator.userAgent)

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  pending: boolean
  title: string
  subtitle: string
  children: React.ReactNode
}

/**
 * Phones: the planner lives in a bottom sheet over a full-screen map. Closed, a peek strip with
 * the trip summary stays at the bottom; swipe up from it or tap it to open.
 */
export function PhoneSheet({ open, onOpenChange, pending, title, subtitle, children }: Props) {
  return (
    <>
      {/* Outside the drawer on purpose: a closed drawer is aria-hidden, which would hide this
          strip from screen readers. It sits *under* MUI's invisible swipe area, because MUI only
          starts a swipe-to-open when the touch lands on that area itself; the area forwards taps
          (see slotProps.swipeArea) and this button still serves keyboard and screen readers. */}
      {!open && (
        <ButtonBase
          onClick={() => onOpenChange(true)}
          aria-controls="trip-panel"
          aria-expanded={false}
          aria-label={`${title}. Open trip planner`}
          sx={(t) => ({
            position: 'fixed',
            bottom: 0,
            left: 0,
            right: 0,
            height: SHEET_PEEK_PX,
            // Just below MUI's swipe area (drawer - 1), so touches reach the area and can swipe.
            zIndex: t.zIndex.drawer - 2,
            display: 'block',
            textAlign: 'left',
            px: 2,
            pt: 2,
            bgcolor: 'background.paper',
            borderTopLeftRadius: t.spacing(2),
            borderTopRightRadius: t.spacing(2),
            boxShadow: `0 -6px 16px ${alpha(t.palette.common.black, 0.12)}`,
            overflow: 'hidden',
          })}
        >
          <Grabber />
          {pending && <LinearProgress sx={{ position: 'absolute', top: 0, left: 0, right: 0 }} />}
          <Typography variant="subtitle2" noWrap>
            {title}
          </Typography>
          <Typography variant="caption" color="text.secondary" noWrap component="p">
            {subtitle}
          </Typography>
        </ButtonBase>
      )}

      <SwipeableDrawer
        anchor="bottom"
        open={open}
        onOpen={() => onOpenChange(true)}
        onClose={() => onOpenChange(false)}
        swipeAreaWidth={SHEET_PEEK_PX}
        disableSwipeToOpen={false}
        disableBackdropTransition={!iOS}
        disableDiscovery={iOS}
        // Stay mounted while closed so the form keeps its values.
        keepMounted
        slotProps={{
          // A tap on the peek strip lands here, not on the button below it.
          swipeArea: { onClick: () => onOpenChange(true), sx: { cursor: 'pointer' } },
          paper: {
            id: 'trip-panel',
            'aria-label': 'Trip planner',
            sx: (t) => ({
              height: '88dvh',
              borderTopLeftRadius: t.spacing(2),
              borderTopRightRadius: t.spacing(2),
              overflow: 'hidden',
            }),
          },
        }}
      >
        <ButtonBase
          onClick={() => onOpenChange(false)}
          aria-label="Close trip planner and show the map"
          sx={{ display: 'block', height: 24, flexShrink: 0, position: 'relative' }}
        >
          <Grabber />
        </ButtonBase>
        <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto' }}>{children}</Box>
      </SwipeableDrawer>
    </>
  )
}

function Grabber() {
  return (
    <Box
      sx={{
        position: 'absolute',
        top: 8,
        left: '50%',
        width: 36,
        height: 4,
        ml: '-18px',
        borderRadius: 2,
        bgcolor: 'grey.300',
      }}
    />
  )
}
