import csv
import json
from jinja2 import Environment, FileSystemLoader
import sys
import os
import asyncio
from playwright.async_api import async_playwright



async def take_screenshots(browser, file_path, output_dir):
    page = await browser.new_page()
    abs_path = os.path.abspath(file_path)
    file_url = f"file:///{abs_path.replace(os.sep, '/')}"
    file_stem = os.path.splitext(os.path.basename(file_path))[0]
    
    # Remove 'output_' prefix for cleaner image names if desired, or keep unique ID
    # keeping full stem to avoid collisions if ID/States are same
    
    print(f" taking screenshots for: {file_path}")

    await page.goto(file_url)

    # Wait for fonts to load
    await page.evaluate("document.fonts.ready")

    # --- Instagram Version ---
    # Unscale for high-res capture
    await page.evaluate("document.getElementById('insta-box').style.transform = 'scale(1)'")
    await page.set_viewport_size({"width": 1080, "height": 1350}) # Match element size
    # No waiting for separate animations if we wait for fonts/network, but kept 500ms just in case per original request (or simplified)
    # User said add 'wait for' logic for fonts, but didn't say remove animations wait. Kept generic wait or rely on networkidle?
    # Keeping 500ms safety buffer.
    await page.wait_for_timeout(500) 
    await page.locator('#insta-box').screenshot(path=os.path.join(output_dir, f"{file_stem}_instagram.png"))

    # --- Landscape Version ---
    await page.evaluate("document.getElementById('land-box').style.transform = 'scale(1)'")
    await page.set_viewport_size({"width": 1200, "height": 630})
    await page.wait_for_timeout(500)
    await page.locator('#land-box').screenshot(path=os.path.join(output_dir, f"{file_stem}_landscape.png"))
    
    
    await page.close()

async def main():
    # Setup Jinja2
    env = Environment(loader=FileSystemLoader('.'))
    template = env.get_template('template.html')

    # Ensure output directory exists
    output_dir = os.path.join(os.getcwd(), 'output')
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        
        try:
            with open('polls.csv', 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f, skipinitialspace=True)
                if reader.fieldnames:
                    print(f"CSV Headers: {reader.fieldnames}")

                for i, row in enumerate(reader):
                    row_id = row.get('ID', '').strip()
                    state = row.get('State', '').strip()
                    question = row.get('Question', '').strip()
                    subhead = row.get('Subhead', '').strip()
                    labels_str = row.get('Labels', '').strip()
                    values_str = row.get('Values', '').strip()
                    
                    if not question: # Skip empty rows
                        continue

                    # Filter: Only process 'TOTAL' rows
                    if state.upper() != 'TOTAL':
                        print(f"Skipping {row_id} - {state} (Not TOTAL)")
                        continue

                    print(f"Processing {row_id} - {state}: {question}")

                    labels = [l.strip() for l in labels_str.split(',')]
                    try:
                        values = [int(v.strip()) for v in values_str.split(',')]
                    except ValueError as e:
                        print(f"Error parsing numbers for {row_id}-{state}: {e}")
                        continue

                    if len(labels) != len(values):
                        print(f"Warning: Number of labels ({len(labels)}) and values ({len(values)}) do not match for {row_id}-{state}.")

                    if len(labels) != len(values):
                        print(f"Warning: Number of labels ({len(labels)}) and values ({len(values)}) do not match for {row_id}-{state}.")

                    # --- Custom Data Processing for "Serious" polls ---
                    # Logic: Combine "Extremely Serious" (idx 0) and "Very Serious" (idx 1).
                    # Retain "Somewhat Serious" and "Not a Problem".
                    # Color Mapping:
                    # - Extremely/Very Serious -> Teal (#0D9488)
                    # - Somewhat Serious -> Orange (#F97316)
                    # - Not a Problem -> Grey/Neutral (#D1D5DB)
                    
                    processed_labels = []
                    processed_values = []
                    processed_colors = []
                    
                    if len(values) >= 4:
                        # Combine first two
                        combined_val = values[0] + values[1]
                        processed_values.append(combined_val)
                        processed_labels.append("Extremely / Very Serious")
                        processed_colors.append('#0D9488') # Teal
                        
                        # Somewhat Serious (originally idx 2)
                        processed_values.append(values[2])
                        processed_labels.append(labels[2]) # Keep original label name or force "Somewhat Serious"
                        processed_colors.append('#F97316') # Orange
                        
                        # Not a Problem (originally idx 3, or last item)
                        # We specifically want "Not a Problem" to be grey.
                        processed_values.append(values[3])
                        processed_labels.append(labels[3])
                        processed_colors.append('#D1D5DB') # Grey
                        
                    else:
                        # Fallback for other data shapes (if any)
                        processed_values = values
                        processed_labels = labels
                        # Basic palette fallback
                        palette = ['#0D9488', '#F97316', '#FACC15', '#4ADE80', '#1F2937']
                        processed_colors = palette[:len(values)]


                    total_percent = values[0] + values[1] if len(values) >= 2 else 0 # Still sum of original first two

                    legend_items = []
                    for idx, label in enumerate(processed_labels):
                        legend_items.append({'label': label, 'color': processed_colors[idx], 'value': processed_values[idx]})

                    poll_data = {
                        'series': processed_values,
                        'labels': processed_labels,
                        'colors': processed_colors
                    }
                    poll_data_json = json.dumps(poll_data)
                    
                    html_output = template.render(
                        question=question,
                        subhead=subhead,
                        state=state,
                        total_percent=total_percent,
                        poll_data_json=poll_data_json,
                        legend_items=legend_items
                    )
                    
                    output_filename = f'output_{row_id}_{state}.html'
                    with open(output_filename, 'w', encoding='utf-8') as out:
                        out.write(html_output)
                        
                    print(f"Generated {output_filename}")
                    
                    # Take screenshots immediately after generation
                    await take_screenshots(browser, output_filename, output_dir)
                    
        except FileNotFoundError:
            print("Error: polls.csv not found.")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            import traceback
            traceback.print_exc()

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())

