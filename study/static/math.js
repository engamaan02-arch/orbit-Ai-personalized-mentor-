if (window.renderMathInElement) {
  document.querySelectorAll('main, #content-main').forEach(root => {
    renderMathInElement(root, {
      delimiters: [
        {left: '\\(', right: '\\)', display: false},
        {left: '\\[', right: '\\]', display: true},
        {left: '$$', right: '$$', display: true},
        {left: '$', right: '$', display: false}
      ],
      trust: false, throwOnError: false, maxSize: 10, maxExpand: 300,
      ignoredTags: ['script','noscript','style','textarea','pre','code','option','output'],
      errorCallback: () => {}
    });
  });
}
