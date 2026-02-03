import csv
import json
import asyncio
from jinja2 import Environment, FileSystemLoader
import sys
import os
from playwright.async_api import async_playwright
import re
import glob
import shutil

def cleanup():
    """Delete old output files to prevent duplicates."""
    print("Cleaning up old files...")
    # Delete HTML output from root
    for f in glob.glob("output_Q*.html"):
        try:
            os.remove(f)
        except OSError:
            pass
    # Delete PNG outputs
    output_dir = os.path.join(os.getcwd(), 'output')
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir)

async def take_screenshots(browser, file_path, output_dir):
    page = await browser.new_page()
    abs_path = os.path.abspath(file_path)
    file_url = f"file:///{abs_path.replace(os.sep, '/')}"
    file_stem = os.path.splitext(os.path.basename(file_path))[0]
    
    print(f" taking screenshots for: {file_path}")

    await page.goto(file_url)
    await page.evaluate("document.fonts.ready")

    # --- Instagram Version ---
    await page.evaluate("document.getElementById('insta-box').style.transform = 'scale(1)'")
    await page.set_viewport_size({"width": 1080, "height": 1350})
    await page.wait_for_timeout(500) 
    await page.locator('#insta-box').screenshot(path=os.path.join(output_dir, f"{file_stem}_instagram.png"))

    # --- Landscape Version ---
    await page.evaluate("document.getElementById('land-box').style.transform = 'scale(1)'")
    await page.set_viewport_size({"width": 1200, "height": 630})
    await page.wait_for_timeout(500)
    await page.locator('#land-box').screenshot(path=os.path.join(output_dir, f"{file_stem}_landscape.png"))
    
    await page.close()

async def main():
    # Run cleanup
    cleanup()

    # Load exceptions configuration
    exceptions = {}
    if os.path.exists('exceptions.json'):
        with open('exceptions.json', 'r', encoding='utf-8') as f:
            exceptions = json.load(f)

    # Setup Jinja2
    env = Environment(loader=FileSystemLoader('.'))
    
    # Map of templates string to loaded template objects
    templates = {
        "index.html": env.get_template('index.html'),
        "stacked_bar.html": env.get_template('stacked_bar.html'),
        "split_bar.html": env.get_template('split_bar.html')
    }

    # Ensure output directory exists
    output_dir = os.path.join(os.getcwd(), 'output')
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        
        try:
            with open('CCpoll 2026 data - TOTALS.csv', 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f, skipinitialspace=True)
                
                for i, row in enumerate(reader):
                    row_id = row.get('ID', '').strip()
                    state_raw = row.get('State', '').strip()
                    state = state_raw or "TOTAL"
                    
                    # Skip questions that are now part of grouped graphics
                    if "Q19" <= row_id <= "Q26" or row_id == "Q45":
                        continue

                    # 1. Determine Chart Type and Template
                    csv_chart_type = row.get('Chart type', '').strip().lower()
                    
                    # Apply Exceptions Logic
                    rule_chart_type = csv_chart_type
                    override = exceptions.get('question_overrides', {}).get(row_id, {})
                    if 'chart_type' in override:
                        rule_chart_type = override['chart_type']
                    
                    # Map to template filename
                    template_map = exceptions.get('chart_types', {
                        "donut": "index.html",
                        "split": "split_bar.html",
                        "bar": "stacked_bar.html"
                    })
                    
                    template_file = template_map.get(rule_chart_type) or exceptions.get('default_chart', 'stacked_bar.html')
                    current_template = templates.get(template_file)
                    
                    # Selective regeneration filter
                    target_ids = None # Removed filter for Phase 4 full regeneration
                    # Grouped graphics are handled separately, so this list is for row-based questions.
                    if target_ids and row_id not in target_ids:
                        continue
                    
                    # --- Color Rotation Logic ---
                    # Palette Pairs: [Primary, Secondary, Mid-Dark]
                    # We will rotate through these based on row index (i)
                    WESTERN_PALETTES = [
                        {"name": "Teal",   "high": "#0D9488", "mid": "#2DD4BF", "complement": "#F97316"}, # Comp: Orange
                        {"name": "Orange", "high": "#F97316", "mid": "#FB923C", "complement": "#0D9488"}, # Comp: Teal
                        {"name": "Yellow", "high": "#EAB308", "mid": "#FDE047", "complement": "#0EA5E9"}, # Comp: Blue
                        {"name": "Green",  "high": "#65A30D", "mid": "#A3E635", "complement": "#F97316"}, # Comp: Orange
                        {"name": "Blue",   "high": "#0EA5E9", "mid": "#38BDF8", "complement": "#EAB308"}  # Comp: Yellow
                    ]
                    # Specific overrides for questions that should stick to specific colors can be handled in exceptions.json
                    # But for now, we just rotate.
                    palette_idx = i % len(WESTERN_PALETTES)
                    current_palette = WESTERN_PALETTES[palette_idx]
                    
                    # Header color matches "High" seriousness color
                    header_color = current_palette["high"]
                    # Divider color matches "Complement"
                    divider_color = current_palette["complement"]

                    # Determine Chart Colors
                    # Split Bars (Binary) use Primary + Complement
                    # Others (Spectrum) use Primary + Mid
                    if rule_chart_type == "split":
                         bar_color_1 = header_color
                         bar_color_2 = divider_color
                    else:
                         bar_color_1 = header_color
                         bar_color_2 = current_palette["mid"]

                    # 2. Extract Data
                    issue_label = row.get('Issue_Label', '').strip()
                    
                    # State styling in header (Q12 Utah, Q36 New Mexico)
                    question = issue_label
                    if row_id in ["Q12", "Q13", "Q14"]:
                        # User request: Header fits in 2 lines for Q12. 
                        # We can try to balance or force a break. 
                        if row_id == "Q12" and ":" in question:
                            parts = question.split(":", 1)
                            question = f"{parts[0]}:<br>{parts[1].strip()}"
                        
                        # Q13 and Q14 branding: Match Q36 style (Medium Uppercase, divider color)
                        # Replicating Q36's successful span class but handling uppercase.
                        utah_span = f"<span class='font-medium uppercase' style='color:{divider_color}'>"
                        question = re.sub(r'UTAH:', f"{utah_span}Utah:</span>", question, flags=re.IGNORECASE)
                        question = re.sub(r'UTAH(?!:)', f"{utah_span}Utah</span>", question, flags=re.IGNORECASE)
                    if row_id == "Q36":
                        question = question.replace("NEW MEXICO:", f"<span class='font-medium uppercase' style='color:{divider_color}'>New Mexico:</span>")
                        question = question.replace("NEW MEXICO", f"<span class='font-medium uppercase' style='color:{divider_color}'>New Mexico</span>")
                    
                    custom_colors = override.get('legend_colors')
                    if custom_colors and 'Seriousness_High' in custom_colors:
                        header_color = custom_colors['Seriousness_High']
                    
                    # Force Teal/Orange specific pair for Water Threats
                    if "THREATS TO WATER QUALITY AND SUPPLY" in question.upper():
                        header_color = "#0D9488" # Teal
                        divider_color = "#F97316" # Orange


                    subhead = override.get('subhead') or row.get('Subhead', '').strip()
                    caption = row.get('caption', '').strip()
                    
                    # Highlight keywords in caption
                    if issue_label and caption:
                        highlight_tag = "<span class='font-bold border-b-4 border-western-yellow'>\\g<0></span>"
                        pattern = re.compile(re.escape(issue_label), re.IGNORECASE)
                        caption = pattern.sub(highlight_tag, caption)
                    
                    # Global Highlights: support/oppose (Excluding Q15, Q41)
                    if row_id not in ["Q15", "Q41"]:
                        for word in ["support", "oppose"]:
                            pattern = re.compile(f"\\b{word}\\b", re.IGNORECASE)
                            caption = pattern.sub(f"<span class='font-extrabold border-b-2 border-western-yellow' style='color:{header_color}'>{word}</span>", caption)
                            subhead = pattern.sub(f"<span class='font-extrabold' style='color:{header_color}'>{word}</span>", subhead)

                    # Grammar fixes: "is" vs "are" for plural/compound subjects
                    plural_ids = ['Q2', 'Q5', 'Q10', 'Q11', 'Q12', 'Q14', 'Q15', 'Q26', 'Q39', 'Q40', 'Q41']
                    if row_id in plural_ids:
                        caption = caption.replace(" is a ", " are a ")
                        caption = caption.replace(" is important ", " are important ")
                        caption = caption.replace(" is a serious ", " are a serious ")

                    # Apply Extra Highlights from exceptions
                    extra_highlights = override.get('extra_highlights', [])
                    for phrase in extra_highlights:
                        h_tag = f"<span class='font-bold border-b-4' style='border-color:{divider_color}'>\\g<0></span>"
                        p = re.compile(re.escape(phrase), re.IGNORECASE)
                        caption = p.sub(h_tag, caption)

                    # --- Chart Data Preparation ---
                    poll_data = {}
                    
                    # Check exceptions for custom legend colors (Q42, Q43, Q44)
                    custom_colors = override.get('legend_colors')
                    
                    # 3. Handle Numbers and Legends (Parsed BEFORE chart specific logic)
                    try:
                        def parse_int(val):
                            val = str(val).strip()
                            if not val or val == '*' or val == '-': return 0
                            try: return int(val)
                            except: return 0

                        s_high = parse_int(row.get('Seriousness_High', 0))
                        s_mid = parse_int(row.get('Seriousness_Mid', 0))
                        s_not = parse_int(row.get('Not_a_Problem', 0))
                        s_hidden = parse_int(row.get('Hidden_DK_REF', 0))
                        
                        # Q46 Specific: Remove "NA" graph (Not_a_Problem)
                        if row_id == "Q46":
                            s_not = 0 # Force 0 to hide it
                            
                        raw_values = {
                            "Seriousness_High": s_high,
                            "Seriousness_Mid": s_mid,
                            "Not_a_Problem": s_not,
                            "Hidden_DK_REF": s_hidden
                        }
                    except ValueError as e:
                        print(f"Error parsing numbers for {row_id}: {e}")
                        continue

                    if rule_chart_type == "donut":
                        chart_labels = ["Strongly/Somewhat Support", "Total Oppose", "Unsure/Refused"] # Default placeholder
                        # Attempt to use legend labels if available
                        labels_map = override.get('legend_labels', {})
                        l_high = labels_map.get('Seriousness_High', 'Seriousness High')
                        l_mid = labels_map.get('Seriousness_Mid', 'Seriousness Mid')
                        l_not = labels_map.get('Not_a_Problem', 'Not a Problem')
                        
                        # Use dynamic colors
                        row_colors = [bar_color_1, bar_color_2, "#D1D5DB"] # High, Mid, Grey
                        
                        if custom_colors:
                            # If custom colors exist, use them
                            row_colors = [
                                custom_colors.get('Seriousness_High', bar_color_1),
                                custom_colors.get('Seriousness_Mid', bar_color_2),
                                custom_colors.get('Not_a_Problem', '#D1D5DB')
                            ]

                    # 3. Handle Numbers and Legends
                    try:
                        def parse_int(val):
                            val = str(val).strip()
                            if not val or val == '*' or val == '-': return 0
                            try: return int(val)
                            except: return 0

                        s_high = parse_int(row.get('Seriousness_High', 0))
                        s_mid = parse_int(row.get('Seriousness_Mid', 0))
                        s_not = parse_int(row.get('Not_a_Problem', 0))
                        s_hidden = parse_int(row.get('Hidden_DK_REF', 0))
                        
                        # Q46 Specific: Remove "NA" graph (Not_a_Problem)
                        if row_id == "Q46":
                            s_not = 0 # Force 0 to hide it
                            
                        raw_values = {
                            "Seriousness_High": s_high,
                            "Seriousness_Mid": s_mid,
                            "Not_a_Problem": s_not,
                            "Hidden_DK_REF": s_hidden
                        }
                        
                        # Default labels and colors
                        labels = {
                            "Seriousness_High": "Extremely / Very Serious",
                            "Seriousness_Mid": "Somewhat Serious",
                            "Not_a_Problem": "Not a Problem",
                            "Hidden_DK_REF": "DK/Ref"
                        }
                        
                        colors = {
                            "Seriousness_High": bar_color_1, 
                            "Seriousness_Mid": bar_color_2, 
                            "Not_a_Problem": "#D1D5DB", # Grey remains grey
                            "Hidden_DK_REF": "#FFFFFF"   # White
                        }
                        
                        # Apply overrides if they exist
                        override_labels = override.get('legend_labels', {})
                        labels.update(override_labels)
                        
                        override_colors = override.get('legend_colors', {})
                        colors.update(override_colors)
                        
                        # Layout Flags
                        hide_subhead = override.get('hide_subhead', False)
                        caption_above_chart = override.get('caption_above_chart', False)

                        if hide_subhead:
                            subhead = ""

                        processed_values = [s_high, s_mid, s_not, s_hidden]
                        processed_labels = [labels["Seriousness_High"], labels["Seriousness_Mid"], labels["Not_a_Problem"], labels["Hidden_DK_REF"]]
                        processed_colors = [colors["Seriousness_High"], colors["Seriousness_Mid"], colors["Not_a_Problem"], colors["Hidden_DK_REF"]]
                        
                        big_num_label = row.get('Big_Number_Label', '').strip()
                        total_percent = big_num_label.replace('%', '') if big_num_label else str(s_high)
                        
                        # Legend items (exclude hidden)
                        legend_items = []
                        legend_keys = ["Seriousness_High", "Seriousness_Mid", "Not_a_Problem"]
                        for key in legend_keys:
                            # Skip 0 value items in legend ONLY if it's Not_a_Problem (user requested remove NA for Q46)
                            if row_id == "Q46" and key == "Not_a_Problem":
                                continue
                                
                            legend_items.append({
                                'label': labels[key],
                                'color': colors[key],
                                'value': raw_values[key]
                            })
                        
                        # Bar items preparation
                        bar_items = []
                        
                        if rule_chart_type == "split":
                            # Split Bar expects "major" and "minor" keys in a single item (or multiple for grouped)
                             bar_items.append({
                                'label': caption if caption else (subhead if subhead else ""),
                                'major': s_high,
                                'minor': s_mid,
                                'not_a_threat': s_not,
                                'label_high': labels["Seriousness_High"],
                                'label_mid': labels["Seriousness_Mid"]
                            })
                        else:
                            # Stacked Bar / Generic expects list of segments
                            bar_keys = ["Seriousness_High", "Seriousness_Mid", "Not_a_Problem", "Hidden_DK_REF"]
                            for key in bar_keys:
                                bar_items.append({
                                    'label': labels[key],
                                    'color': colors[key],
                                    'value': raw_values[key],
                                    'is_hidden': (key == "Hidden_DK_REF" or colors[key].upper() == "#FFFFFF")
                                })
                                
                    except ValueError as e:
                        print(f"Error parsing numbers for {row_id}: {e}")
                        continue

                    if rule_chart_type == "donut":
                        chart_labels = ["Strongly/Somewhat Support", "Total Oppose", "Unsure/Refused"] # Default placeholder
                        # Attempt to use legend labels if available
                        labels_map = override.get('legend_labels', {})
                        l_high = labels_map.get('Seriousness_High', 'Seriousness High')
                        l_mid = labels_map.get('Seriousness_Mid', 'Seriousness Mid')
                        l_not = labels_map.get('Not_a_Problem', 'Not a Problem')
                        
                        # Use dynamic colors
                        row_colors = [bar_color_1, bar_color_2, "#D1D5DB"] # High, Mid, Grey
                        
                        if custom_colors:
                            # If custom colors exist, use them
                            row_colors = [
                                custom_colors.get('Seriousness_High', bar_color_1),
                                custom_colors.get('Seriousness_Mid', bar_color_2),
                                custom_colors.get('Not_a_Problem', '#D1D5DB')
                            ]

                        poll_data = {
                            'series': [s_high, s_mid, s_not],
                            'labels': [l_high, l_mid, l_not],
                            'colors': row_colors
                        }

                    # 4. Render and Save
                    poll_data_json = json.dumps(poll_data)
                    
                    # Merge override flags into template context
                    template_context = {
                        'row_id': row_id,
                        'question': question,
                        'subhead': subhead,
                        'state': state,
                        'total_percent': total_percent,
                        'poll_data_json': poll_data_json,
                        'legend_items': legend_items,
                        'bar_items': bar_items,
                        'caption': caption,
                        'caption_above_chart': caption_above_chart,
                        'header_color': header_color, # Pass dynamic color to template
                        'divider_color': divider_color,
                        'bar_color_1': bar_color_1,
                        'bar_color_2': bar_color_2
                    }
                    template_context.update(override) # Inject all override flags (shrink_chart, extra_padding_insta, etc.)

                    html_output = current_template.render(**template_context)
                    
                    output_filename = f'output_{row_id or "row"}_{state or "data"}.html'
                    with open(output_filename, 'w', encoding='utf-8') as out:
                        out.write(html_output)
                        
                    print(f"Generated {output_filename} using {template_file}")
                    
                    # 5. Take screenshots
                    await take_screenshots(browser, output_filename, output_dir)
                    
            # --- New: Process Water Threats Grouped Graphic ---
            water_threats_file = 'CCpoll 2026 data - WaterThreats.csv'
            if os.path.exists(water_threats_file):
                print(f"Processing grouped graphic: {water_threats_file}")
                with open(water_threats_file, 'r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f, skipinitialspace=True)
                    rows = list(reader)
                    
                    threat_items = []
                    for row in rows:
                        s_high = parse_int(row.get('Seriousness_High', 0))
                        s_mid = parse_int(row.get('Seriousness_Mid', 0))
                        s_not = parse_int(row.get('Not_a_Problem', 0))
                        
                        caption = row.get('caption', '').strip()
                        # User request: Trim "aging water infrastructure" if too long
                        if "aging water infrastructure" in caption.lower():
                            caption = "Aging water infrastructure"

                        threat_items.append({
                            'label': caption,
                            'total_threat': s_high + s_mid,
                            'major': s_high,
                            'minor': s_mid,
                            'not_a_threat': s_not,
                            'big_number': f"{s_high + s_mid}%"
                        })
                    
                    # Grouped context
                    water_context = {
                        'question': "Threats to water quality and supply",
                        'subhead': "Westerners believe their state's water supply is threatened by:",
                        'items': threat_items,
                        'state': "TOTAL",
                        'header_color': '#0D9488',
                        'divider_color': '#F97316', 
                        'bar_color_1': '#0D9488',
                        'bar_color_2': '#2DD4BF'
                    }
                    water_template = templates.get("water_threats.html") or env.get_template("water_threats.html")
                    html_output = water_template.render(**water_context)
                    
                    output_filename = 'output_WATER_THREATS_GROUPED.html'
                    with open(output_filename, 'w', encoding='utf-8') as out:
                        out.write(html_output)
                    
                    await take_screenshots(browser, output_filename, output_dir)

            # --- New: Process Q45 Energy Sources ---
            q45_file = 'CCpoll 2026 data - Q45.csv'
            if os.path.exists(q45_file):
                print(f"Processing special graphic: {q45_file}")
                with open(q45_file, 'r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f, skipinitialspace=True)
                    rows = list(reader)
                    if rows:
                        row = rows[0]
                        categories = [
                            {"label": "Solar Power", "value": parse_int(row.get('Solar', 0)), "color": "#0D9488"}, # Teal
                            {"label": "Wind Power", "value": parse_int(row.get('Wind', 0)), "color": "#2DD4BF"},  # Lighter Teal
                            {"label": "Natural Gas", "value": parse_int(row.get('Natural Gas', 0)), "color": "#F97316"}, # Orange
                            {"label": "Nuclear", "value": parse_int(row.get('Nuclear', 0)), "color": "#FB923C"}, # Lighter Orange
                            {"label": "Energy Efficiency", "value": parse_int(row.get('Efficiency', 0)), "color": "#FACC15"}, # Yellow
                            {"label": "Oil", "value": parse_int(row.get('Oil', 0)), "color": "#9CA3AF"}, # Grey
                            {"label": "Coal", "value": parse_int(row.get('Coal', 0)), "color": "#4B5563"} # Dark Grey
                        ]
                        
                        # Sort categories for cleaner visual if desired (optional)
                        # categories.sort(key=lambda x: x['value'], reverse=True)

                        poll_data = {
                            'series': [c['value'] for c in categories],
                            'labels': [c['label'] for c in categories],
                            'colors': [c['color'] for c in categories]
                        }
                        
                        q45_context = {
                            'question': row.get('Issue_Label', 'Energy Source Preferences'),
                            'subhead': row.get('Caption', ''), # Note: CSV has 'Caption' capitalized
                            'legend_items': categories,
                            'poll_data_json': json.dumps(poll_data),
                            'state': "TOTAL",
                            'header_color': '#0D9488',
                            'divider_color': '#F97316',
                            'bar_color_1': '#0D9488',
                            'bar_color_2': '#F97316'
                        }
                        q45_template = templates.get("q45_donut.html") or env.get_template("q45_donut.html")
                        html_output = q45_template.render(**q45_context)
                        
                        output_filename = 'output_Q45_ENERGY_SOURCES.html'
                        with open(output_filename, 'w', encoding='utf-8') as out:
                            out.write(html_output)
                        
                        await take_screenshots(browser, output_filename, output_dir)

        except FileNotFoundError:
            print("Error: CCpoll 2026 data - TOTALS.csv not found.")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            import traceback
            traceback.print_exc()

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
