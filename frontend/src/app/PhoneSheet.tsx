import { useRef } from 'react'
import Box from '@mui/material/Box'
import ButtonBase from '@mui/material/ButtonBase'
import LinearProgress from '@mui/material/LinearProgress'
import SwipeableDrawer from '@mui/material/SwipeableDrawer'
import Typography from '@mui/material/Typography'
import { alpha } from '@mui/material'

/** Height of the bar that stays visible at the bottom when the sheet is closed. */
export const SHEET_PEEK_PX = 64
const SHEET_HEIGHT = '88dvh'

// Standard screen-reader-only styles; the focus styles below undo them.
const visuallyHidden = {
  border: 0,
  clip: 'rect(0 0 0 0)',
  height: '1px',
  margin: '-1px',
  overflow: 'hidden',
  padding: 0,
  position: 'absolute',
  whiteSpace: 'nowrap',
  width: '1px',
} as const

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
 * Phones: the planner lives in a bottom sheet over a full-screen map. The sheet's top bar,
 * with the trip summary, pokes out above the screen edge while closed (MUI's "swipeable edge"
 * pattern), so the bar and the sheet are one piece: swipe or tap the bar to open, tap to close.
 */
export function PhoneSheet({ open, onOpenChange, pending, title, subtitle, children }: Props) {
  const barRef = useRef<HTMLButtonElement>(null)

  return (
    <>
      {/* A closed drawer is hidden from screen readers, bar included, so keyboard and screen
          reader users get this button instead. It only shows when focused. */}
      {!open && (
        <ButtonBase
          onClick={() => onOpenChange(true)}
          aria-controls="trip-panel"
          aria-expanded={false}
          sx={(t) => ({
            ...visuallyHidden,
            '&:focus-visible': {
              clip: 'auto',
              width: 'auto',
              height: 'auto',
              margin: 0,
              whiteSpace: 'normal',
              position: 'fixed',
              left: t.spacing(2),
              right: t.spacing(2),
              bottom: SHEET_PEEK_PX + 8,
              zIndex: t.zIndex.drawer + 1,
              p: 1.5,
              bgcolor: 'background.paper',
              borderRadius: 1,
              outline: `2px solid ${t.palette.primary.main}`,
            },
          })}
        >
          {title}. Open trip planner
        </ButtonBase>
      )}

      <SwipeableDrawer
        anchor="bottom"
        open={open}
        onOpen={() => onOpenChange(true)}
        onClose={() => onOpenChange(false)}
        swipeAreaWidth={SHEET_PEEK_PX}
        disableSwipeToOpen={false}
        // The bar sits over MUI's swipe area, so a swipe starting on it must count too.
        allowSwipeInChildren={(event) => barRef.current?.contains(event.target as Node) ?? false}
        disableBackdropTransition={!iOS}
        disableDiscovery={iOS}
        // Stay mounted while closed so the form keeps its values.
        keepMounted
        slotProps={{
          paper: {
            id: 'trip-panel',
            'aria-label': 'Trip planner',
            sx: {
              height: `calc(${SHEET_HEIGHT} - ${SHEET_PEEK_PX}px)`,
              // The bar hangs above the paper's top edge and carries the shadow, so the two
              // read as one surface.
              overflow: 'visible',
              boxShadow: 'none',
            },
          },
        }}
      >
        <ButtonBase
          ref={barRef}
          onClick={() => onOpenChange(!open)}
          aria-label={open ? 'Close trip planner and show the map' : `${title}. Open trip planner`}
          aria-expanded={open}
          // Closed, the drawer is aria-hidden; the button above takes over for the keyboard.
          tabIndex={open ? 0 : -1}
          sx={(t) => ({
            position: 'absolute',
            top: -SHEET_PEEK_PX,
            left: 0,
            right: 0,
            height: SHEET_PEEK_PX,
            // Stays visible while MUI hides the closed drawer around it.
            visibility: 'visible',
            display: 'block',
            textAlign: 'left',
            px: 2,
            pt: 2,
            bgcolor: 'background.paper',
            borderTopLeftRadius: t.spacing(2),
            borderTopRightRadius: t.spacing(2),
            // Upward only: offset + spread cancel the blur below, so no line under the bar.
            boxShadow: `0 -8px 12px -4px ${alpha(t.palette.common.black, 0.14)}`,
            overflow: 'hidden',
          })}
        >
          <Grabber />
          {pending && <LinearProgress sx={{ position: 'absolute', top: 0, left: 0, right: 0 }} />}
          <Typography variant="subtitle2" noWrap>
            {title}
          </Typography>
          <Typography variant="caption" color="text.secondary" noWrap component="p">
            {open ? 'Tap here or swipe down to show the map' : subtitle}
          </Typography>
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
