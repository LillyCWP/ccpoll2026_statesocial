/**
 * ApexCharts Configuration and Initialization
 */

document.addEventListener('DOMContentLoaded', () => {

    // Common Chart Options - Western Theme
    const chartOptions = {
        series: (window.pollData && window.pollData.series) ? window.pollData.series : [63, 37], // Use dynamic data if available

        chart: {
            type: 'donut',
            fontFamily: 'Inter, sans-serif',
            animations: {
                enabled: true,
                easing: 'easeinout',
                speed: 800,
            },
            background: 'transparent'
        },
        labels: (window.pollData && window.pollData.labels) ? window.pollData.labels : ['Strongly Support', 'Somewhat Support'],
        // Bright Western Palette: Bright Teal, Pop Orange, Sunny Yellow, Brighter Sage
        colors: (window.pollData && window.pollData.colors) ? window.pollData.colors : ['#0D9488', '#F97316', '#FACC15', '#4ADE80'],
        plotOptions: {
            pie: {
                donut: {
                    size: '55%', // Thick ring as seen in images
                    labels: {
                        show: false, // Images show the big number OUTSIDE/Next to the chart, not inside usually, or effectively simpler. 
                        // Actually, image 1 shows "89%" overlaying the center but spanning out? 
                        // No, looking closely at "Light Pollution" (Image 1), "89%" is to the RIGHT of the donut. 
                        // "Cost of Living" (Image 2) "98%" is overlapping the donut slightly? No, it's just large text near it.
                        // The donut itself usually has no text INSIDE it in these examples, the text is adjacent.
                        // Disabling inner labels to match the clean "Ring" look.
                    }
                }
            }
        },
        dataLabels: {
            enabled: false
        },
        stroke: {
            show: true,
            colors: ['#ffffff'],
            width: 4 // Thicker strokes for bolder look
        },
        legend: {
            show: false // We will build a custom HTML legend to match the specific "Square - Label" look in the design
        },
        tooltip: {
            theme: 'light',
            style: {
                fontSize: '14px',
                fontFamily: 'Open Sans, sans-serif'
            }
        }
    };

    // Instantiate Chart 1 (Portrait)
    // We need a deep copy for the second instance if we want to modify them independently, 
    // but for now passing the same options object is fine as ApexCharts clones it internally usually.
    // However, to be safe:
    const options1 = JSON.parse(JSON.stringify(chartOptions));
    const chart1 = new ApexCharts(document.querySelector("#chart-portrait"), options1);
    chart1.render();

    // Instantiate Chart 2 (Landscape)
    const options2 = JSON.parse(JSON.stringify(chartOptions));
    // Verify user might want side-legend for landscape? Keeping bottom for now to ensure consistency.
    const chart2 = new ApexCharts(document.querySelector("#chart-landscape"), options2);
    chart2.render();

    // Apply custom legend colors from data-attributes (to resolve HTML linting issues)
    document.querySelectorAll('.legend-dot').forEach(dot => {
        if (dot.dataset.color) {
            dot.style.backgroundColor = dot.dataset.color;
        }
    });
});
