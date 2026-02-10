def parse_int(val):
    """Helper to safely parse integers from CSV strings."""
    val = str(val).strip()
    if not val or val == '*' or val == '-': return 0
    try: return int(val)
    except: return 0

def cleanup():
    """Delete old output files to prevent duplicates."""
    print("Cleaning up old files...")
    output_dir = os.path.join(os.getcwd(), 'output')
    if os.path.exists(output_dir):
        try:
            shutil.rmtree(output_dir, ignore_errors=True)
        except:
            pass
    
    os.makedirs(os.path.join(output_dir, 'html'), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'png'), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'pdf'), exist_ok=True)

async def take_screenshots(browser, file_path, png_dir, pdf_dir=None):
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
    await page.locator('#insta-box').screenshot(path=os.path.join(png_dir, f"{file_stem}_instagram.png"))

    # --- Landscape Version ---
    await page.evaluate("document.getElementById('land-box').style.transform = 'scale(1)'")
    await page.set_viewport_size({"width": 1200, "height": 630})
    await page.wait_for_timeout(500)
    await page.locator('#land-box').screenshot(path=os.path.join(png_dir, f"{file_stem}_landscape.png"))
    
    # --- PDF Generation (Vector) ---
    if pdf_dir:
        # Check if we need to generate PDF for this file
        # Q45 Landscape, Q46 Instagram/Landscape, Water Threats Instagram
        needs_pdf = False
        pdf_mode = []

        if "Q45" in file_stem:
            pdf_mode.append("landscape")
        elif "Q46" in file_stem:
            pdf_mode.append("instagram")
            pdf_mode.append("landscape")
        elif "WATER_THREATS" in file_stem:
            pdf_mode.append("instagram")
        
        for mode in pdf_mode:
            print(f"Generating PDF for {file_stem} ({mode})")
            
            # Reset page state for PDF print
            await page.reload()
            await page.evaluate("document.fonts.ready")
            
            # Additional wait for animations (especially for Q45 donut)
            wait_time = 2000 if "Q45" in file_stem else 1000
            await page.wait_for_timeout(wait_time)
            
            target_id = 'insta-box' if mode == 'instagram' else 'land-box'
            width = '1080px' if mode == 'instagram' else '1200px'
            height = '1350px' if mode == 'instagram' else '630px'
            
            # Inject CSS to isolate the element at 0,0 and hide everything else
            css = f"""
                @page {{ margin: 0; size: {width} {height}; }}
                body {{ margin: 0; padding: 0 !important; display: block !important; overflow: hidden; }}
                body > * {{ display: none !important; }}
                #{target_id} {{ 
                    display: flex !important; 
                    position: fixed !important; 
                    top: 0 !important; 
                    left: 0 !important; 
                    margin: 0 !important; 
                    transform: none !important; 
                    z-index: 9999;
                }}
                /* Ensure parent containers are visible if needed, but in this case check structure */
                /* Usually templates are body > div#insta-container > div#insta-box */
                /* So we need to ensure parents are visible? No, absolute positioning breaks it out of flow */
                /* Actually, if #insta-box is inside a hidden #insta-container, it might remain hidden */
                /* Let's reparent the target box to body to be safe */
            """
            
            # Execute the isolation script
            await page.evaluate(f"""
                const style = document.createElement('style');
                style.innerHTML = `{css}`;
                document.head.appendChild(style);
                
                const target = document.getElementById('{target_id}');
                document.body.appendChild(target); // Move to body to avoid parent scaling/hiding issues
            """)
            
            try:
                if os.path.exists(os.path.join(pdf_dir, f"{file_stem}_{mode}.pdf")):
                    try:
                        os.remove(os.path.join(pdf_dir, f"{file_stem}_{mode}.pdf"))
                    except PermissionError:
                        print(f"Skipping {file_stem}_{mode}.pdf - Permission Denied (File Open)")
                        continue

                await page.pdf(path=os.path.join(pdf_dir, f"{file_stem}_{mode}.pdf"), width=width, height=height, print_background=True)
            except Exception as e:
                print(f"Failed to generate PDF for {file_stem}: {e}")

    await page.close()

async def main():
    # Run cleanup
    cleanup()

    # Define paths
    DATA_DIR = 'data'
    TEMPLATE_DIR = 'templates'
    CONFIG_DIR = 'config'
    OUTPUT_DIR = 'output'
    HTML_OUT_DIR = os.path.join(OUTPUT_DIR, 'html')
    PNG_OUT_DIR = os.path.join(OUTPUT_DIR, 'png')
    PDF_OUT_DIR = os.path.join(OUTPUT_DIR, 'pdf')

    # Load exceptions configuration
    exceptions = {}
    exceptions_path = os.path.join(CONFIG_DIR, 'exceptions.json')
    if os.path.exists(exceptions_path):
        with open(exceptions_path, 'r', encoding='utf-8') as f:
            exceptions = json.load(f)

    # Setup Jinja2
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    
    # Map of templates string to loaded template objects
    template_files = ["index.html", "stacked_bar.html", "split_bar.html", "water_threats.html", "q45_donut.html"]
    templates = {tf: env.get_template(tf) for tf in template_files if os.path.exists(os.path.join(TEMPLATE_DIR, tf))}

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        
        try:
            totals_csv = os.path.join(DATA_DIR, 'CCpoll 2026 data - TOTALS.csv')
            with open(totals_csv, 'r', encoding='utf-8-sig') as f:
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
                    
                    if not current_template:
                        print(f"Warning: Template {template_file} not found for {row_id}")
                        continue

                    # --- Color Rotation Logic ---
                    WESTERN_PALETTES = [
                        {"name": "Teal",   "high": "#0D9488", "mid": "#2DD4BF", "complement": "#F97316"},
                        {"name": "Orange", "high": "#F97316", "mid": "#FB923C", "complement": "#0D9488"},
                        {"name": "Yellow", "high": "#EAB308", "mid": "#FDE047", "complement": "#0EA5E9"},
                        {"name": "Green",  "high": "#65A30D", "mid": "#A3E635", "complement": "#F97316"},
                        {"name": "Blue",   "high": "#0369A1", "mid": "#7DD3FC", "complement": "#EAB308"}
                    ]
                    palette_idx = i % len(WESTERN_PALETTES)
                    current_palette = WESTERN_PALETTES[palette_idx]
                    
                    header_color = current_palette["high"]
                    divider_color = current_palette["complement"]

                    if rule_chart_type == "split":
                         bar_color_1 = header_color
                         bar_color_2 = divider_color
                    else:
                         bar_color_1 = header_color
                         bar_color_2 = current_palette["mid"]

                    # 2. Extract Data
                    issue_label = row.get('Issue_Label', '').strip()
                    question = issue_label
                    
                    if row_id in ["Q12", "Q13", "Q14"]:
                        if row_id == "Q12" and ":" in question:
                            parts = question.split(":", 1)
                            question = f"{parts[0]}:<br>{parts[1].strip()}"
                        
                        utah_span = f"<span class='font-medium uppercase' style='color:{divider_color}'>"
                        question = re.sub(r'UTAH:', f"{utah_span}Utah:</span>", question, flags=re.IGNORECASE)
                        question = re.sub(r'UTAH(?!:)', f"{utah_span}Utah</span>", question, flags=re.IGNORECASE)
                    if row_id == "Q36":
                        question = question.replace("NEW MEXICO:", f"<span class='font-medium uppercase' style='color:{divider_color}'>New Mexico:</span>")
                        question = question.replace("NEW MEXICO", f"<span class='font-medium uppercase' style='color:{divider_color}'>New Mexico</span>")
                    
                    custom_colors = override.get('legend_colors')
                    if custom_colors and 'Seriousness_High' in custom_colors:
                        header_color = custom_colors['Seriousness_High']
                    
                    if "THREATS TO WATER QUALITY AND SUPPLY" in question.upper():
                        header_color = "#0D9488"
                        divider_color = "#F97316"

                    subhead = override.get('subhead') or row.get('Subhead', '').strip()
                    caption = row.get('caption', '').strip()
                    
                    if issue_label and caption:
                        highlight_tag = "<span class='font-bold border-b-4 border-western-yellow'>\\g<0></span>"
                        pattern = re.compile(re.escape(issue_label), re.IGNORECASE)
                        caption = pattern.sub(highlight_tag, caption)
                    
                    if row_id not in ["Q15", "Q41"]:
                        for word in ["support", "oppose"]:
                            pattern = re.compile(f"\\b{word}\\b", re.IGNORECASE)
                            caption = pattern.sub(f"<span class='font-extrabold border-b-2 border-western-yellow' style='color:{header_color}'>{word}</span>", caption)
                            subhead = pattern.sub(f"<span class='font-extrabold' style='color:{header_color}'>{word}</span>", subhead)

                    plural_ids = ['Q2', 'Q5', 'Q10', 'Q11', 'Q12', 'Q14', 'Q15', 'Q26', 'Q39', 'Q40', 'Q41']
                    if row_id in plural_ids:
                        caption = caption.replace(" is a ", " are a ").replace(" is important ", " are important ").replace(" is a serious ", " are a serious ")

                    extra_highlights = override.get('extra_highlights', [])
                    for phrase in extra_highlights:
                        h_tag = f"<span class='font-bold border-b-4' style='border-color:{divider_color}'>\\g<0></span>"
                        p = re.compile(re.escape(phrase), re.IGNORECASE)
                        caption = p.sub(h_tag, caption)

                    # 3. Handle Numbers and Legends
                    s_high = parse_int(row.get('Seriousness_High', 0))
                    s_mid = parse_int(row.get('Seriousness_Mid', 0))
                    s_not = parse_int(row.get('Not_a_Problem', 0))
                    s_hidden = parse_int(row.get('Hidden_DK_REF', 0))
                    
                    if row_id == "Q46": s_not = 0
                        
                    raw_values = {"Seriousness_High": s_high, "Seriousness_Mid": s_mid, "Not_a_Problem": s_not, "Hidden_DK_REF": s_hidden}
                    labels = {"Seriousness_High": "Extremely / Very Serious", "Seriousness_Mid": "Somewhat Serious", "Not_a_Problem": "Not a Problem", "Hidden_DK_REF": "DK/Ref"}
                    colors = {"Seriousness_High": bar_color_1, "Seriousness_Mid": bar_color_2, "Not_a_Problem": "#D1D5DB", "Hidden_DK_REF": "#FFFFFF"}
                    
                    labels.update(override.get('legend_labels', {}))
                    colors.update(override.get('legend_colors', {}))
                    
                    hide_subhead = override.get('hide_subhead', False)
                    caption_above_chart = override.get('caption_above_chart', False)
                    if hide_subhead: subhead = ""

                    big_num_label = row.get('Big_Number_Label', '').strip()
                    total_percent = big_num_label.replace('%', '') if big_num_label else str(s_high)
                    
                    legend_items = []
                    for key in ["Seriousness_High", "Seriousness_Mid", "Not_a_Problem"]:
                        if row_id == "Q46" and key == "Not_a_Problem": continue
                        legend_items.append({'label': labels[key], 'color': colors[key], 'value': raw_values[key]})
                    
                    bar_items = []
                    if rule_chart_type == "split":
                         bar_items.append({
                            'label': caption if caption else (subhead if subhead else ""),
                            'major': s_high, 'minor': s_mid, 'not_a_threat': s_not,
                            'label_high': labels["Seriousness_High"], 'label_mid': labels["Seriousness_Mid"]
                        })
                    else:
                        for key in ["Seriousness_High", "Seriousness_Mid", "Not_a_Problem", "Hidden_DK_REF"]:
                            bar_items.append({
                                'label': labels[key], 'color': colors[key], 'value': raw_values[key],
                                'is_hidden': (key == "Hidden_DK_REF" or colors[key].upper() == "#FFFFFF")
                            })

                    poll_data = {}
                    if rule_chart_type == "donut":
                        poll_data = {
                            'series': [s_high, s_mid, s_not],
                            'labels': [labels['Seriousness_High'], labels['Seriousness_Mid'], labels['Not_a_Problem']],
                            'colors': [colors['Seriousness_High'], colors['Seriousness_Mid'], colors['Not_a_Problem']]
                        }

                    # 4. Render and Save
                    template_context = {
                        'row_id': row_id, 'question': question, 'subhead': subhead, 'state': state,
                        'total_percent': total_percent, 'poll_data_json': json.dumps(poll_data),
                        'legend_items': legend_items, 'bar_items': bar_items, 'caption': caption,
                        'caption_above_chart': caption_above_chart, 'header_color': header_color,
                        'divider_color': divider_color, 'bar_color_1': bar_color_1, 'bar_color_2': bar_color_2
                    }
                    template_context.update(override)

                    html_output = current_template.render(**template_context)
                    output_filename = f'output_{row_id or "row"}_{state or "data"}.html'
                    output_path = os.path.join(HTML_OUT_DIR, output_filename)
                    with open(output_path, 'w', encoding='utf-8') as out:
                        out.write(html_output)
                        
                    print(f"Generated {output_path}")
                    await take_screenshots(browser, output_path, PNG_OUT_DIR, PDF_OUT_DIR)
                    
            # --- Water Threats Grouped Graphic ---
            water_threats_csv = os.path.join(DATA_DIR, 'CCpoll 2026 data - WaterThreats.csv')
            if os.path.exists(water_threats_csv):
                print(f"Processing grouped graphic: {water_threats_csv}")
                with open(water_threats_csv, 'r', encoding='utf-8-sig') as f:
                    rows = list(csv.DictReader(f, skipinitialspace=True))
                    threat_items = []
                    for row in rows:
                        s_high, s_mid, s_not = parse_int(row.get('Seriousness_High', 0)), parse_int(row.get('Seriousness_Mid', 0)), parse_int(row.get('Not_a_Problem', 0))
                        caption = row.get('caption', '').strip()
                        # Capitalize first letter of caption segments if needed, specifically for "Aging..."
                        if caption.lower().startswith("aging water"): 
                            caption = "Aging water infrastructure"
                        elif caption:
                            caption = caption[0].upper() + caption[1:]

                        threat_items.append({'label': caption, 'total_threat': s_high + s_mid, 'major': s_high, 'minor': s_mid, 'not_a_threat': s_not, 'big_number': f"{s_high + s_mid}%"})
                    
                    # Sort by total threat (major + minor) descending
                    threat_items.sort(key=lambda x: x['total_threat'], reverse=True)
                    
                    water_context = {
                        'question': "Threats to water quality and supply",
                        'subhead': "Westerners believe their state's water supply is threatened by:",
                        'items': threat_items, 'state': "TOTAL", 'header_color': '#0D9488',
                        'divider_color': '#F97316', 'bar_color_1': '#0D9488', 'bar_color_2': '#2DD4BF'
                    }
                    water_template = templates.get("water_threats.html")
                    if water_template:
                        html_output = water_template.render(**water_context)
                        output_path = os.path.join(HTML_OUT_DIR, 'output_WATER_THREATS_GROUPED.html')
                        with open(output_path, 'w', encoding='utf-8') as out:
                            out.write(html_output)
                        await take_screenshots(browser, output_path, PNG_OUT_DIR, PDF_OUT_DIR)

            # --- Q45 Energy Sources ---
            q45_csv = os.path.join(DATA_DIR, 'CCpoll 2026 data - Q45.csv')
            if os.path.exists(q45_csv):
                print(f"Processing special graphic: {q45_csv}")
                with open(q45_csv, 'r', encoding='utf-8-sig') as f:
                    rows = list(csv.DictReader(f, skipinitialspace=True))
                    if rows:
                        row = rows[0]
                        categories = [
                            {"label": "Solar Power", "value": parse_int(row.get('Solar', 0)), "color": "#0D9488"},
                            {"label": "Wind Power", "value": parse_int(row.get('Wind', 0)), "color": "#2DD4BF"},
                            {"label": "Natural Gas", "value": parse_int(row.get('Natural Gas', 0)), "color": "#F97316"},
                            {"label": "Nuclear", "value": parse_int(row.get('Nuclear', 0)), "color": "#FB923C"},
                            {"label": "Energy Efficiency", "value": parse_int(row.get('Efficiency', 0)), "color": "#FACC15"},
                            {"label": "Oil", "value": parse_int(row.get('Oil', 0)), "color": "#9CA3AF"},
                            {"label": "Coal", "value": parse_int(row.get('Coal', 0)), "color": "#4B5563"}
                        ]
                        poll_data = {'series': [c['value'] for c in categories], 'labels': [c['label'] for c in categories], 'colors': [c['color'] for c in categories]}
                        q45_context = {
                            'question': row.get('Issue_Label', 'Energy Source Preferences'),
                            'subhead': row.get('Caption', ''), 'legend_items': categories,
                            'poll_data_json': json.dumps(poll_data), 'state': "TOTAL",
                            'header_color': '#0D9488', 'divider_color': '#F97316',
                            'bar_color_1': '#0D9488', 'bar_color_2': '#F97316'
                        }
                        q45_template = templates.get("q45_donut.html")
                        if q45_template:
                            html_output = q45_template.render(**q45_context)
                            output_path = os.path.join(HTML_OUT_DIR, 'output_Q45_ENERGY_SOURCES.html')
                            with open(output_path, 'w', encoding='utf-8') as out:
                                out.write(html_output)
                            await take_screenshots(browser, output_path, PNG_OUT_DIR, PDF_OUT_DIR)

        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            import traceback
            traceback.print_exc()

        await browser.close()

if __name__ == "__main__":
    import csv, json, asyncio, os, re, shutil, glob
    from jinja2 import Environment, FileSystemLoader
    from playwright.async_api import async_playwright
    asyncio.run(main())
