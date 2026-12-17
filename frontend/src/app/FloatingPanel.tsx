import ChevronLeftRoundedIcon from '@mui/icons-material/ChevronLeftRounded'
import MenuOpenRoundedIcon from '@mui/icons-material/MenuOpenRounded'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import IconButton from '@mui/material/IconButton'
import LinearProgress from '@mui/material/LinearProgress'
import Tooltip from '@mui/material/Tooltip'
import { alpha } from '@mui/material'

export const PANEL_WIDTH = 420
/** Gap between the floating panel and the window edge (px; also used for map padding). */
export const PANEL_GAP_PX = 12

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  pending: boolean
  /** Label for the button that brings the hidden panel back. */
  showLabel: string
  children: (hideButton: React.ReactNode) => React.ReactNode
}

/** Desktop: a frosted-glass panel floating over the map, which can slide away. */
export function FloatingPanel({ open, onOpenChange, pending, showLabel, children }: Props) {
  const hideButton = (
    <Tooltip title="Hide panel">
      <IconButton
        aria-label="Hide trip panel"
        aria-controls="trip-panel"
        aria-expanded={open}
        onClick={() => onOpenChange(false)}
        size="small"
        sx={{ mt: -0.5, mr: -1 }}
      >
        <ChevronLeftRoundedIcon />
      </IconButton>
    </Tooltip>
  )

  return (
    <>
      <Box
        component="aside"
        id="trip-panel"
        aria-label="Trip planner"
        // Hidden, not unmounted, so the form keeps what was typed.
        inert={!open}
        sx={(t) => ({
          position: 'absolute',
          zIndex: 2,
          top: PANEL_GAP_PX,
          left: PANEL_GAP_PX,
          bottom: PANEL_GAP_PX,
          width: PANEL_WIDTH,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          border: 1,
          borderColor: alpha(t.palette.common.white, 0.6),
          borderRadius: 2,
          boxShadow: t.shadows[8],
          // Frosted glass over the map. Blur stays moderate: the map redraws every frame
          // while panning, and the blur is recomputed with it.
          bgcolor: alpha(t.palette.background.paper, 0.8),
          backdropFilter: 'blur(14px) saturate(160%)',
          WebkitBackdropFilter: 'blur(14px) saturate(160%)',
          '@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))': {
            bgcolor: 'background.paper',
          },
          transform: open ? 'none' : `translateX(calc(-100% - ${2 * PANEL_GAP_PX}px))`,
          visibility: open ? 'visible' : 'hidden',
          transition: t.transitions.create(['transform', 'visibility'], {
            duration: t.transitions.duration.standard,
            easing: t.transitions.easing.easeInOut,
          }),
          '@media (prefers-reduced-motion: reduce)': { transition: 'none' },
        })}
      >
        {pending && (
          <LinearProgress sx={{ position: 'absolute', top: 0, left: 0, right: 0, zIndex: 1 }} />
        )}
        <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto' }}>{children(hideButton)}</Box>
      </Box>

      {!open && (
        <Button
          onClick={() => onOpenChange(true)}
          aria-controls="trip-panel"
          aria-expanded={false}
          startIcon={<MenuOpenRoundedIcon sx={{ transform: 'scaleX(-1)' }} />}
          sx={(t) => ({
            position: 'absolute',
            zIndex: 2,
            top: PANEL_GAP_PX,
            left: PANEL_GAP_PX,
            px: 2,
            color: 'text.primary',
            bgcolor: alpha(t.palette.background.paper, 0.85),
            backdropFilter: 'blur(10px)',
            WebkitBackdropFilter: 'blur(10px)',
            boxShadow: t.shadows[4],
            '&:hover': { bgcolor: 'background.paper' },
          })}
        >
          {showLabel}
        </Button>
      )}
    </>
  )
}
