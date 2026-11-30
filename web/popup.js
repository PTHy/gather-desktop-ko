const statusText = document.querySelector('#status');
const toggle = document.querySelector('#toggle');

async function load() {
  const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
  const request = message => chrome.tabs.sendMessage(tab.id, message, {frameId: 0});
  const {enabled} = await request({type: 'get'});
  statusText.textContent = enabled ? '한국어를 사용 중입니다.' : 'Gather의 언어 설정을 사용 중입니다.';
  toggle.textContent = enabled ? '기본 언어로 전환하고 새로고침' : '한국어로 전환하고 새로고침';
  toggle.hidden = false;
  toggle.onclick = async () => {
    toggle.disabled = true;
    try {
      await request({type: 'set', enabled: !enabled});
      await chrome.tabs.reload(tab.id);
      window.close();
    } catch {
      statusText.textContent = 'Gather 탭에서 새로고침한 뒤 다시 시도하세요.';
    }
  };
}

load().catch(() => {
  statusText.textContent = 'Gather 웹 탭에서 열어 주세요. 설치 직후에는 해당 탭을 먼저 새로고침하세요.';
});
