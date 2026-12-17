import { createTheme } from '@mui/material/styles'

// Spotter's brand: deep teal for controls, bright turquoise for the main call to action,
// dark navy text on it. Turquoise is too light for controls on white (about 1.6:1), so
// sliders, switches and focus rings use the deep teal, which passes contrast checks.
const SPOTTER_TEAL = '#008080'
const SPOTTER_TURQUOISE = '#40e0d0'
const SPOTTER_NAVY = '#0b1a26'

export const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: SPOTTER_TEAL,
      dark: '#006666',
      light: SPOTTER_TURQUOISE,
      contrastText: '#fff',
    },
    background: { default: '#f4f6f8', paper: '#ffffff' },
    text: { primary: SPOTTER_NAVY },
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily: '"Inter Variable", "Inter", system-ui, -apple-system, "Segoe UI", sans-serif',
    h1: { fontSize: '1.25rem', fontWeight: 700 },
    subtitle2: { fontWeight: 600 },
    button: { textTransform: 'none', fontWeight: 600 },
  },
  components: {
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: {
          variants: [
            {
              // The one filled primary button is the main action: turquoise with navy text.
              props: { variant: 'contained', color: 'primary' },
              style: {
                backgroundColor: SPOTTER_TURQUOISE,
                color: SPOTTER_NAVY,
                '&:hover': { backgroundColor: '#2fcfbf' },
              },
            },
          ],
        },
      },
    },
    MuiPaper: { defaultProps: { elevation: 0 } },
    MuiTextField: { defaultProps: { size: 'small', fullWidth: true } },
  },
})
