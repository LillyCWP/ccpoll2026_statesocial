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
*   **Layout**: Split 50/50.
    *   Left: Chart.
    *   Right: Large Text Group (Bottom aligned).
*   **Footer**: Pinned to bottom (`absolute bottom-0`).
*   **Visuals**: Clean, white background (Mountains removed).

## Usage

1.  Open `index.html` in any modern web browser.
2.  Requires an internet connection for Tailwind CSS and ApexCharts CDNs.
