(()=>{const langs=["ja","en","zh-CN","ko","es","pt-BR","fr"];let saved;try{saved=localStorage.getItem('prism-pop-locale-v1')}catch{}
const chosen=[new URLSearchParams(location.search).get('lang'),saved].find(l=>langs.includes(l));
const byBrowser=(navigator.languages||[navigator.language]).map(v=>langs.find(l=>l.split('-')[0]===v.toLowerCase().split('-')[0])).find(Boolean);
location.replace((document.documentElement.dataset.folder||'./')+(chosen||byBrowser||'en')+'.html')})();
