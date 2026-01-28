# Infographic Generator Templates
**Project:** State of the Rockies - Conservation in the West 2026

This project contains HTML/JS templates for generating automated infographic cards. The designs are built with a "Hybrid Bright Western" theme, combining clean modern typography with a vibrant nature-inspired color palette.

## Project Structure

*   **`index.html`**: The main entry point. Contains the HTML structure for both the **Instagram Portrait (1080x1350)** and **Twitter/Web Landscape (1200x630)** layouts.
*   **`js/main.js`**: Logic for rendering the Donut charts using the ApexCharts library.
*   **`css/styles.css`**: Custom styles for animations and specific layout overrides not handled by Tailwind.
*   **`assets/`**: Contains the logo (`logo.jpg`).

## Design System

The current design is a **"Hybrid Bright Western"** style:

*   **Typography**: `Inter` (Google Fonts) for a clean, modern, and legible look. Headlines are bold/extrabold.
*   **Color Palette**:
    *   **Teal**: `#0D9488` (Primary Brand Color)
    *   **Pop Orange**: `#F97316` (Highlight)
    *   **Sunny Yellow**: `#FACC15` (Accents)
    *   **Bright Sage**: `#4ADE80` (Supporting Nature Tone)
    *   **Dark Gray**: `#1F2937` (Text)
*   **Visual Elements**:
    *   **Footer**: A clean, "rugged" but simple line drawing of mountain silhouettes on a white background. Includes the "State of the Rockies" logo.
    *   **Charts**: Thick-ringed Donut charts with a minimalist aesthetic.

## Current Layout Status (Round 20 Refinements)

### Instagram Portrait (1080x1350)
*   **Layout Structure**: Stacked Vertical Flow with Visual Offsetting.
    *   **Header**: Full-width bold orange underline.
    *   **Chart**: Massive sized (1050px), shifted Left (`-ml-44`) to create asymmetrical balance.
    *   **Text Group**: Centered below chart. "63%" is massive; "OPPOSE" is large/bold for hierarchy.
    *   **Legend**: Absolute positioned on the **Right** side (`right-16`), arranged in vertical rows.
    *   **Footer**: Pinned to bottom (`absolute bottom-0`) to ensure visibility.
*   **Visuals**: Clean, white background (Mountains removed).

### Landscape (1200x630)
*   **Layout**: Symmetrical Split (5/12 Chart vs 7/12 Content).
*   **Header**: Full-width **Pop Orange** underline.
    *   **Margins**: Strictly symmetrical `px-16` (64px) on both sides.
    *   **Typography**: `h1` with `text-wrap: balance` to prevent orphans and distribute text evenly.
*   **Vertical Balance**:
    *   **Condensed Header**: Reduced height and lower bottom margin to pull body content upward.
    *   **Body Centering**: The main content block (chart and text) is vertically centered (`justify-center`) within the remaining space between the header line and the footer.
*   **Footer**: Pinned to bottom (`absolute bottom-0`).

## Design System & Typography

The design follows a **"Hybrid Bright Western"** aesthetic:

*   **Typography**: `Inter` (Google Fonts).
    *   **Headers**: 60px ExtraBold, All-Caps, Tracking-tight. Uses `text-wrap: balance`.
    *   **Captions**: 30px-48px (scaled), Light/Normal. Uses `text-wrap: pretty` for readability.
    *   **Percentages**: Massive 128px Bold for immediate impact.
*   **Color Palette**:
    *   **Teal**: `#0D9488` (Titles & Primary accents)
    *   **Pop Orange**: `#F97316` (Underlines & Highlighting)
    *   **Dark Gray**: `#1F2937` (Main body text)
*   **Symmetry Rule**: All horizontal gaps must be symmetrical. The left margin of the title must match the right boundary of the underline and the right padding of the legend.

## Usage

1.  Open `index.html` to preview the templates.
2.  Run `python generate.py` to batch-process all poll questions from the CSV data.
3.  Output is saved to the `/output` directory as high-resolution PNGs.

1.  Open `index.html` in any modern web browser.
2.  Requires an internet connection for Tailwind CSS and ApexCharts CDNs.
