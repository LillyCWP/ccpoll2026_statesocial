# Infographic Generator Templates
**Project:** State of the Rockies - Conservation in the West 2026

Automated infographic generation system for the 2026 Conservation in the West poll. This system converts poll data (CSV) into high-resolution social media graphics (Instagram Portrait and Twitter/Web Landscape) and vector PDFs using HTML/JS templates and Playwright.

## Project Structure

*   **`generate.py`**: The core Python engine. Reads data, merges overrides, renders templates, and takes high-res screenshots.
*   **`templates/`**:
    *   **`stacked_bar.html`**: Default template for showing serious vs. non-serious segments.
    *   **`split_bar.html`**: For choice-based questions (e.g., Energy vs. Conservation).
    *   **`water_threats.html`**: Grouped list template for multiple threat categories.
    *   **`q45_donut.html`**: Specialized multi-segment (7+) donut chart template.
    *   **`index.html`**: Legacy/Donut chart template.
*   **`exceptions.json`**: Global configuration for question-specific overrides (labels, colors, layout).
*   **`assets/`**: Brand assets including the "State of the Rockies" logo (`logo_new.png`).
*   **`output/`**:
    *   **`html/`**: Rendered HTML files used for screenshotting (can be viewed in browser for testing).
    *   **`png/`**: Final high-resolution graphics for social media.
    *   **`pdf/`**: Vector PDF output for specific files (e.g., Water Threats, Q45) to allow for manual editing in Illustrator.

## Configuration & Overrides (`exceptions.json`)

The system uses `exceptions.json` to handle the unique requirements of different poll questions without changing the core script.

### Override Options:
*   **`chart_type`**: `bar`, `split`, or `donut`.
*   **`legend_labels`**: Custom text for Seriousness_High, Seriousness_Mid, etc.
*   **`legend_colors`**: Hex codes for specific segments.
*   **`hide_subhead`**: Boolean to remove the secondary question text.
*   **`caption_above_chart`**: Moves the descriptive caption element.
*   **`subhead`**: Custom subhead text if different from CSV.
*   **`extra_highlights`**: List of phrases to highlight in the caption.

## Automatic Styling Rules

The generator includes hardcoded "smart styling" logic to ensure consistent branding:

*   **Keywords**: The words **support** and **oppose** are automatically highlighted with `text-western-teal`, `font-extrabold`, and a `border-b-2 border-western-yellow` style in all captions and subheads.
*   **State Highlights**: "Utah" and "New Mexico" are automatically styled with `text-western-pop` in headers for relevant questions (Q12-Q14, Q36).
*   **Opposition Swap**: For Q28, Q29, Q31, Q32, and Q34, the logic automatically prioritizes opposition metrics and labels to match the prompt framing.
*   **Water Threats**: Automatically sorts items by "Total Threat" (Major + Minor) in descending order and capitalizes "Aging water infrastructure".

## Design System: "Hybrid Bright Western"

A vibrant, nature-inspired palette designed for clarity and impact.

*   **Typography**: [Inter](https://fonts.google.com/specimen/Inter) (Google Fonts).
    *   **Headers**: 60px ExtraBold, All-Caps.
    *   **Percentages**: 128px Bold for primary data points.
*   **Color Palette**:
    *   **Teal**: `#0D9488` (Primary/Support)
    *   **Light Teal/Aqua**: `#2DD4BF` (Secondary segments)
    *   **Pop Orange**: `#F97316` (Highlight/Underline)
    *   **Western Yellow**: `#FACC15` (Accents)
    *   **Blue (Updated)**: `#0369A1` (Deep Blue), `#7DD3FC` (Light Sky Blue) - *Optimized for contrast*
    *   **Gray**: `#D1D5DB` (Oppose/Not a Problem)
*   **Layouts & Responsive Design**:
    - **Margins**: All templates use a consistent **90% width** (`max-w-4xl` logic) to ensure content never hits the screen edges.
    - **Font Scaling**: 
        - **Instagram (Portrait)**: Uses larger font sizes (80% of Land scale) to ensure mobile readability.
        - **Landscape**: Uses stabilized font sizes to prevent header/chart overlapping.
    - **Layout Flags**:
        - `shrink_chart`: Reduces chart size to make room for exceptionally long captions.
        - `fixed_stack`: Forces number + subhead into a horizontal block (used for "of westerners are concerned" style questions).
        - `extra_padding_insta`: Adds vertical whitespace for better balance.

## Setup & Usage

### 1. Requirements
*   Python 3.8+
*   Playwright (with Chromium)
*   Jinja2

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Run Generation
Ensure your data files are present:
- `CCpoll 2026 data - TOTALS.csv`
- `CCpoll 2026 data - WaterThreats.csv`
- `CCpoll 2026 data - Q45.csv`

Then run:

```bash
python generate.py
```

All graphics will be exported to the `/output/png/` folder as both `_instagram.png` and `_landscape.png`. The underlying HTML templates are saved to `/output/html/` for debugging.
Selected infographics are also exported as PDFs to `/output/pdf/` for vector editing.
