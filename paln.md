멋진 아이디어입니다! **Streamlit**으로 웹 인터페이스를 만들고, **feedparser**로 RSS를 읽은 뒤, **Google Generative AI SDK**로 Gemini를 호출하는 구조로 만들 수 있습니다.

바로 실행해 볼 수 있도록 **단계별 가이드와 전체 코드**를 작성해 드립니다.

---

### 1. 사전 준비 (라이브러리 설치)

터미널(또는 커맨드 프롬프트)을 열고 필요한 라이브러리를 설치하세요.

```bash
pip install streamlit feedparser google-generativeai
```

*   `streamlit`: 웹 앱 프레임워크
*   `feedparser`: RSS 피드 파싱 도구
*   `google-generativeai`: 구글 Gemini API 연동 도구

---

### 2. 전체 코드 작성 (`app.py`)

아래 코드를 복사해서 `app.py`라는 파일로 저장하세요.

```python
import streamlit as st
import feedparser
import google.generativeai as genai
import re

# --- 페이지 설정 ---
st.set_page_config(page_title="RSS 뉴스 AI 분석기", layout="wide")

st.title("📰 RSS 뉴스 피드 AI 분석기 (with Gemini)")
st.markdown("RSS 피드 주소를 입력하면 Gemini가 뉴스를 요약하고 분석해줍니다.")

# --- 사이드바: 설정 ---
with st.sidebar:
    st.header("설정 (Settings)")
    # API 키를 세션 상태에 저장하여 재사용
    if 'api_key' not in st.session_state:
        st.session_state.api_key = ""
    api_key = st.text_input("Google Gemini API Key", type="password", value=st.session_state.api_key)
    if api_key != st.session_state.api_key:
        st.session_state.api_key = api_key
    st.caption("[Google AI Studio](https://aistudio.google.com/app/apikey)에서 키를 발급받으세요.")
    
    # 기본값으로 구글 뉴스(한국) RSS 제공
    default_rss = "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko"
    rss_url = st.text_input("RSS 피드 URL", value=default_rss)
    
    st.divider()
    
    # 프롬프트 스타일 선택
    analysis_type = st.radio(
        "분석 스타일",
        ("3줄 요약", "핵심 키워드 추출", "긍정/부정 감성 분석", "개발자 관점 분석")
    )
    
    submit_btn = st.button("뉴스 가져오기")

# --- 메인 로직 ---

# Gemini 모델 설정 함수
def get_gemini_response(text, style, key):
    try:
        genai.configure(api_key=key)
        model = genai.GenerativeModel('gemini-1.5-flash') # 빠르고 저렴한 모델 사용
        
        prompt = ""
        if style == "3줄 요약":
            prompt = f"다음 뉴스 내용을 한국어로 핵심만 3줄로 요약해줘:\n\n{text}"
        elif style == "핵심 키워드 추출":
            prompt = f"다음 뉴스에서 가장 중요한 핵심 키워드 5개를 해시태그(#) 형식으로 뽑아줘:\n\n{text}"
        elif style == "긍정/부정 감성 분석":
            prompt = f"다음 뉴스의 어조가 긍정적인지, 부정적인지, 중립적인지 분석하고 그 이유를 한 문장으로 설명해줘:\n\n{text}"
        elif style == "개발자 관점 분석":
            prompt = f"다음 뉴스를 IT 개발자나 엔지니어 관점에서 어떤 의미가 있는지, 기술적 시사점을 분석해줘:\n\n{text}"
            
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"에러 발생: {str(e)}"

# 뉴스 가져오기 버튼 클릭 시
if submit_btn:
    if not api_key:
        st.warning("⚠️ 사이드바에 Google Gemini API Key를 먼저 입력해주세요.")
    elif not rss_url or not rss_url.strip():
        st.warning("⚠️ RSS 피드 URL을 입력해주세요.")
    else:
        with st.spinner("RSS 피드를 불러오는 중..."):
            try:
                feed = feedparser.parse(rss_url)
                # feedparser의 bozo 플래그로 잘못된 RSS 피드 감지
                if hasattr(feed, 'bozo') and feed.bozo:
                    st.warning(f"⚠️ RSS 피드 파싱 경고: {feed.bozo_exception if hasattr(feed, 'bozo_exception') else '알 수 없는 오류'}")
            except Exception as e:
                st.error(f"RSS 피드를 불러오는 중 오류가 발생했습니다: {str(e)}")
                feed = None
        
        if feed and len(feed.entries) > 0:
            st.success(f"총 {len(feed.entries)}개의 뉴스를 가져왔습니다.")
            st.markdown(f"**출처:** {feed.feed.get('title', 'Unknown Source')}")
            st.divider()

            # 뉴스 아이템 반복 출력 (최신 10개만 예시로 출력, 필요시 조절 가능)
            for entry in feed.entries[:10]: 
                with st.container():
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.subheader(entry.title)
                        st.caption(f"발행일: {entry.get('published', '날짜 정보 없음')}")
                        
                        # 내용이 있으면 내용 표시, 없으면 요약 표시
                        content = entry.get('summary', '')
                        
                        # HTML 태그 제거 (간단한 처리)
                        if content:
                            # 기본적인 HTML 태그 제거
                            content_clean = re.sub(r'<[^>]+>', '', content)
                            content_clean = content_clean.strip()
                        else:
                            content_clean = content
                        
                        with st.expander("원문 보기 (클릭)"):
                            st.write(content_clean if content_clean else "내용 없음")
                            st.markdown(f"[기사 원문 링크]({entry.link})")

                    with col2:
                        # 분석 버튼 (개별 분석으로 API 호출 비용 절약)
                        result_key = f"result_{entry.link}_{analysis_type}"
                        # 저장된 결과가 있으면 표시
                        if result_key in st.session_state:
                            st.info(f"**[{analysis_type}] 결과**")
                            st.write(st.session_state[result_key])
                            if st.button(f"🔄 다시 분석", key=f"reanalyze_{entry.link}"):
                                with st.spinner("Gemini가 생각 중..."):
                                    # HTML 태그가 제거된 깨끗한 텍스트를 Gemini에 전달
                                    result = get_gemini_response(f"제목: {entry.title}\n내용: {content_clean if content_clean else content}", analysis_type, api_key)
                                    st.session_state[result_key] = result
                                    st.rerun()
                        else:
                            if st.button(f"🤖 AI 분석", key=entry.link):
                                with st.spinner("Gemini가 생각 중..."):
                                    # HTML 태그가 제거된 깨끗한 텍스트를 Gemini에 전달
                                    result = get_gemini_response(f"제목: {entry.title}\n내용: {content_clean if content_clean else content}", analysis_type, api_key)
                                    st.session_state[result_key] = result
                                    st.rerun()
                    
                    st.divider()
        elif feed and len(feed.entries) == 0:
            st.warning("⚠️ RSS 피드는 불러왔지만 뉴스 항목이 없습니다. 다른 RSS URL을 시도해보세요.")
        elif feed is None:
            pass  # 에러 메시지는 이미 위에서 표시됨
        else:
            st.error("뉴스를 가져오지 못했습니다. RSS URL을 확인해주세요.")
```

---

### 3. 실행 방법

터미널에서 다음 명령어를 입력합니다.

```bash
streamlit run app.py
```

### 4. 사용 방법

1.  웹 브라우저가 열리면 사이드바에 **Google Gemini API Key**를 입력합니다. (없다면 [Google AI Studio](https://aistudio.google.com/app/apikey)에서 무료로 발급 가능)
2.  **RSS 피드 URL**을 입력합니다. (기본값으로 구글 뉴스 코리아가 들어가 있습니다.)
3.  **'뉴스 가져오기'** 버튼을 누릅니다.
4.  뉴스 목록이 뜨면 각 뉴스 옆에 있는 **'🤖 AI 분석'** 버튼을 눌러 Gemini의 분석 결과를 확인합니다.

### 💡 팁 & 확장 아이디어

*   **모델 변경:** 코드 내 `gemini-1.5-flash`를 `gemini-1.5-pro`로 바꾸면 속도는 조금 느리지만 더 깊이 있는 분석이 가능합니다. (Flash 모델이 빠르고 무료 티어 사용량도 넉넉해서 추천합니다.)
*   **전체 자동화:** 지금은 버튼을 눌러야 분석하지만, 코드를 수정하여 뉴스 리스트를 불러올 때 `for` 루프 안에서 자동으로 `get_gemini_response`를 호출하게 할 수도 있습니다. (단, API 호출 횟수 제한에 주의하세요.)
*   **RSS 추천:**
    *   **TechCrunch:** `https://techcrunch.com/feed/`
    *   **The Verge:** `https://www.theverge.com/rss/index.xml`
    *   **매일경제:** `https://www.mk.co.kr/rss/30000001/`

이제 이 코드를 Cursor AI에 붙여넣고 "디자인을 좀 더 현대적으로 다듬어줘"라고 요청하면 UI도 더 예쁘게 꾸밀 수 있습니다!