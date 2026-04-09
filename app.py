import streamlit as st
from pygooglenews import GoogleNews
from newspaper import Article
from openai import OpenAI
import time

# 1. 페이지 기본 설정 (PC 와이드 화면)
st.set_page_config(page_title="어르신 실시간 뉴스 요약", layout="wide")

# 2. OpenAI 클라이언트 설정 (Secrets에서 키를 가져옴)
# 배포 시 Streamlit Cloud의 Settings -> Secrets에 OPENAI_API_KEY를 등록해야 합니다.
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])
gn = GoogleNews(lang='ko', country='KR')

# 3. 스타일 및 글자 크기 조절 기능 (기본 25pt)
st.sidebar.header("⚙️ 설정")
font_size = st.sidebar.slider("글자 크기 조절", 15, 50, 25)

st.markdown(f"""
    <style>
    html, body, [class*="st-"] {{
        font-size: {font_size}px !important;
        line-height: 1.6;
    }}
    .stButton>button {{
        height: 3em;
        font-size: {font_size}px !important;
        background-color: #007bff;
        color: white;
        border-radius: 10px;
    }}
    .reportview-container .main .block-container {{
        padding-top: 2rem;
    }}
    </style>
    """, unsafe_allow_html=True)

# 4. 음성 안내 함수 (JavaScript 활용)
def announce_voice():
    st.components.v1.html("""
        <script>
            const msg = new SpeechSynthesisUtterance("새로운 뉴스가 도착했습니다");
            msg.lang = 'ko-KR';
            msg.rate = 0.9; // 어르신을 위해 약간 천천히
            window.speechSynthesis.speak(msg);
        </script>
    """, height=0)

# 5. 메인 화면 구성
st.title("👴 어르신 맞춤형 실시간 뉴스 검색기")
st.write("관심 있는 기업명을 입력하고 버튼을 누르시면 AI가 5줄로 요약해 드립니다.")
st.divider()

# 입력 칸 5개 배치
cols = st.columns(5)
user_inputs = []
for i, col in enumerate(cols):
    with col:
        name = st.text_input(f"{i+1}번 기업명", key=f"comp_{i}", placeholder="예: 삼성전자")
        alarm = st.checkbox("음성 알림 받기", key=f"alarm_{i}", value=True)
        user_inputs.append({"name": name, "alarm": alarm})

# 6. 뉴스 검색 및 요약 로직
if st.button("🚀 뉴스 검색 및 요약 시작 (클릭하세요)", use_container_width=True):
    results_cols = st.columns(5)
    any_new_news = False

    for i, item in enumerate(user_inputs):
        if item["name"]:
            with results_cols[i]:
                st.markdown(f"### 📍 {item['name']}")
                
                # 구글 뉴스에서 24시간 이내 뉴스 검색
                search = gn.search(f"{item['name']} when:1d")
                entries = search['entries'][:3] # 상위 3개 선정
                
                if not entries:
                    st.write("최근 24시간 내 뉴스가 없습니다.")
                    continue

                if item["alarm"]:
                    any_new_news = True

                for idx, entry in enumerate(entries):
                    st.markdown(f"**[뉴스 {idx+1}]**")
                    try:
                        # 본문 1000자 추출
                        article = Article(entry.link)
                        article.download()
                        article.parse()
                        content = article.text[:1000]

                        # OpenAI를 이용한 5줄 요약
                        response = client.chat.completions.create(
                            model="gpt-4o",
                            messages=[
                                {"role": "system", "content": "너는 노인분들을 위한 뉴스 요약 전문가야. 뉴스 내용을 번호를 매겨서 딱 5줄로 아주 쉽게 요약해줘. 존댓말을 사용해."},
                                {"role": "user", "content": f"다음 뉴스 본문을 5줄로 요약해줘:\n\n{content}"}
                            ]
                        )
                        st.info(response.choices[0].message.content)
                        st.caption(f"[기사 원문 읽기]({entry.link})")
                    except Exception as e:
                        st.error("요약 중 오류가 발생했습니다.")
    
    # 알림 설정된 기업의 뉴스가 있을 때 음성 재생
    if any_new_news:
        announce_voice()

st.divider()
st.caption("본 서비스는 실시간 뉴스를 AI로 요약하므로 실제 내용과 약간의 차이가 있을 수 있습니다.")