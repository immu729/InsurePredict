const colors = {blue: "#2d5bef", soft: "#8aa5f7", line: "#e7edf7"};

export function trendChart(points) {
  const width = 540;
  const height = 176;
  const left = 38;
  const right = 14;
  const top = 10;
  const bottom = 148;
  const rawMax = Math.max(4, ...points.map(item => item.total));
  const step = Math.ceil(rawMax / 4);
  const max = 4 * step;
  const x = index => left + index / Math.max(1, points.length - 1) * (width - left - right);
  const y = amount => bottom - amount / max * (bottom - top);
  const line = key => points.map((item, index) => `${x(index)},${y(item[key])}`).join(" ");
  const labels = points.length <= 7 ? points.map((_, i) => i) : [0, 5, 10, 15, 20, 25, points.length - 1];
  const formatDate = date => new Intl.DateTimeFormat("en", {month: "short", day: "numeric", timeZone: "UTC"}).format(new Date(date));
  const tooltip = (item, i) => `<circle cx="${x(i)}" cy="${y(item.total)}" r="3" fill="${colors.blue}"><title>${formatDate(item.date)} · ${item.total} total · ${item.interested} interested</title></circle>`;
  return `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="Predictions by day in UTC">
    <defs><linearGradient id="trend-fill" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#b5c8ff" stop-opacity=".67"/><stop offset="1" stop-color="#eff4ff" stop-opacity=".32"/></linearGradient></defs>
    ${[0, 1, 2, 3, 4].map(i => `<path d="M${left} ${y(i * step)}H${width - right}" stroke="${colors.line}" stroke-dasharray="4 4"/><text x="29" y="${y(i * step) + 3}" text-anchor="end">${i * step}</text>`).join("")}
    <polygon points="${left},${bottom} ${line("total")} ${x(points.length - 1)},${bottom}" fill="url(#trend-fill)"/>
    <polyline points="${line("total")}" fill="none" stroke="${colors.blue}" stroke-width="2.3" stroke-linejoin="round"/>
    <polyline points="${line("interested")}" fill="none" stroke="${colors.soft}" stroke-width="2" stroke-linejoin="round" stroke-dasharray="4 4"/>
    ${points.map(tooltip).join("")}
    ${labels.map(i => `<text x="${x(i)}" y="169" text-anchor="${i === points.length - 1 ? "end" : "middle"}">${formatDate(points[i].date)}</text>`).join("")}
  </svg>`;
}

export function curveChart(points, xName, yName, baseline, name) {
  const x = value => 42 + value * 398;
  const y = value => 153 - value * 136;
  const location = points.map(([a, b]) => `${x(a)},${y(b)}`).join(" ");
  const baselineEnd = baseline === "diagonal" ? 1 : baseline;
  const baselineStart = baseline === "diagonal" ? 0 : baseline;
  return `<svg class="chart" viewBox="0 0 456 196" role="img" aria-label="${name}">
    ${[0, .25, .5, .75, 1].map(value => `<path d="M${x(0)} ${y(value)}H${x(1)}" stroke="${colors.line}"/><text x="31" y="${y(value) + 3}" text-anchor="end">${value}</text><text x="${x(value)}" y="169" text-anchor="middle">${value}</text>`).join("")}
    <path d="M${x(0)} ${y(baselineStart)}L${x(1)} ${y(baselineEnd)}" stroke="#9aaac6" stroke-dasharray="5 4"/>
    <polyline points="${location}" fill="none" stroke="${colors.blue}" stroke-width="2.4" stroke-linejoin="round"/>
    <text x="243" y="190" text-anchor="middle">${xName}</text>
    <text transform="translate(10 86) rotate(-90)" text-anchor="middle">${yName}</text>
  </svg>`;
}
