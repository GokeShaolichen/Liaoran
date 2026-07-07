(function() {
  var style = getComputedStyle(document.documentElement);
  var accent = style.getPropertyValue('--accent').trim();
  var accent2 = style.getPropertyValue('--accent2').trim();
  var ink = style.getPropertyValue('--ink').trim();
  var muted = style.getPropertyValue('--muted').trim();
  var rule = style.getPropertyValue('--rule').trim();
  var bg2 = style.getPropertyValue('--bg2').trim();

  // --- Chart: Coverage by Role ---
  var chartCoverage = echarts.init(document.getElementById('chart-coverage'), null, { renderer: 'svg' });
  chartCoverage.setOption({
    animation: false,
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      appendToBody: true,
      backgroundColor: bg2,
      borderColor: rule,
      textStyle: { color: ink }
    },
    legend: {
      data: ['已实现', '仅名称规划'],
      textStyle: { color: muted },
      bottom: 0
    },
    grid: { left: '3%', right: '4%', bottom: '12%', top: '10%', containLabel: true },
    xAxis: {
      type: 'category',
      data: ['任课教师', '班主任', '家长', '学生', '级部领导'],
      axisLine: { lineStyle: { color: rule } },
      axisLabel: { color: muted }
    },
    yAxis: {
      type: 'value',
      axisLine: { lineStyle: { color: rule } },
      splitLine: { lineStyle: { color: rule, opacity: 0.3 } },
      axisLabel: { color: muted }
    },
    series: [
      {
        name: '已实现',
        type: 'bar',
        stack: 'total',
        data: [40, 50, 30, 30, 56],
        itemStyle: { color: accent, borderRadius: [4, 4, 0, 0] },
        label: { show: true, position: 'inside', color: '#fff', formatter: '{c}' }
      },
      {
        name: '仅名称规划',
        type: 'bar',
        stack: 'total',
        data: [0, 0, 0, 0, 0],
        itemStyle: { color: muted, opacity: 0.4 },
        label: { show: false }
      }
    ]
  });
  window.addEventListener('resize', function() { chartCoverage.resize(); });
})();
