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
    
    # Admin 비밀번호 확인
    try:
        admin_password = st.secrets.get("ADMIN_PASSWORD", "")
    except:
        admin_password = ""
    
    # 세션 상태에 인증 상태 초기화
    if 'admin_authenticated' not in st.session_state:
        st.session_state.admin_authenticated = False
    
    # 세션 상태에 RSS 피드 목록 초기화 (항상 필요)
    if 'rss_feeds' not in st.session_state:
        st.session_state.rss_feeds = {
            "구글 뉴스 (한국)": "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko",
            "TechCrunch": "https://techcrunch.com/feed/",
            "The Verge": "https://www.theverge.com/rss/index.xml"
        }
    
    # secrets.toml에서 API 키 불러오기 (항상 필요)
    try:
        default_api_key = st.secrets.get("GEMINI_API_KEY", "")
    except:
        default_api_key = ""
    
    if 'api_key' not in st.session_state:
        st.session_state.api_key = default_api_key
    
    # 비밀번호 입력 및 인증
    if not st.session_state.admin_authenticated:
        st.info("🔒 설정에 접근하려면 Admin 비밀번호를 입력하세요.")
        password_input = st.text_input("Admin 비밀번호", type="password", key="admin_password_input")
        if st.button("인증", key="admin_auth_btn"):
            if password_input == admin_password:
                st.session_state.admin_authenticated = True
                st.success("✅ 인증 성공!")
                st.rerun()
            else:
                st.error("❌ 비밀번호가 올바르지 않습니다.")
        
        st.divider()
        st.markdown("**기본 설정 (읽기 전용)**")
        
        # 인증되지 않은 경우 기본 설정만 표시
        api_key = st.session_state.api_key
        # API 키는 자동으로 로드되며 표시하지 않음
        
        # RSS 피드 선택만 가능 (읽기 전용)
        selected_feeds = st.multiselect(
            "가져올 RSS 피드 선택 (여러 개 선택 가능)",
            options=list(st.session_state.rss_feeds.keys()),
            default=list(st.session_state.rss_feeds.keys())[:1] if st.session_state.rss_feeds else [],
            key="selected_feeds"
        )
        
        st.divider()
        
        # 분야별 심층 브리핑 뉴스룸
        st.subheader("📰 분야별 심층 브리핑 뉴스룸")
        briefing_category = st.selectbox(
            "분야 선택",
            ("전체", "기술/IT", "경제/금융", "정치/사회", "과학/의학", "스포츠", "문화/연예", "국제"),
            key="briefing_category"
        )
        
        submit_btn = st.button("뉴스 가져오기")
    else:
        # 인증 성공 시 설정 표시
        if st.button("🔓 로그아웃", key="admin_logout"):
            st.session_state.admin_authenticated = False
            st.rerun()
        
        st.success("✅ Admin 인증 완료")
        st.divider()
        
        # API 키는 secrets.toml에서 자동으로 로드되며 대시보드에 표시하지 않음
        api_key = st.session_state.api_key
        if default_api_key:
            st.info("✅ API 키는 secrets.toml에서 자동으로 로드됩니다.")
        else:
            st.warning("⚠️ secrets.toml에 GEMINI_API_KEY를 설정해주세요.")
        
        st.divider()
        
        # RSS 피드 관리 섹션
        st.subheader("📡 RSS 피드 관리")
        
        # RSS 피드 추가
        with st.expander("➕ RSS 피드 추가"):
            new_feed_name = st.text_input("피드 이름", key="new_feed_name", placeholder="예: 매일경제")
            new_feed_url = st.text_input("RSS URL", key="new_feed_url", placeholder="https://example.com/rss")
            if st.button("추가", key="add_feed"):
                if new_feed_name and new_feed_url:
                    if new_feed_url.strip():
                        st.session_state.rss_feeds[new_feed_name] = new_feed_url.strip()
                        st.success(f"✅ '{new_feed_name}' 피드가 추가되었습니다!")
                        st.rerun()
                    else:
                        st.warning("⚠️ RSS URL을 입력해주세요.")
                else:
                    st.warning("⚠️ 피드 이름과 URL을 모두 입력해주세요.")
        
        # RSS 피드 목록 표시 및 선택
        if st.session_state.rss_feeds:
            st.markdown("**등록된 RSS 피드:**")
            selected_feeds = st.multiselect(
                "가져올 RSS 피드 선택 (여러 개 선택 가능)",
                options=list(st.session_state.rss_feeds.keys()),
                default=list(st.session_state.rss_feeds.keys())[:1] if st.session_state.rss_feeds else [],
                key="selected_feeds"
            )
            
            # RSS 피드 삭제
            with st.expander("🗑️ RSS 피드 삭제"):
                feed_to_delete = st.selectbox(
                    "삭제할 피드 선택",
                    options=list(st.session_state.rss_feeds.keys()),
                    key="delete_feed_select"
                )
                if st.button("삭제", key="delete_feed"):
                    if len(st.session_state.rss_feeds) > 1:
                        del st.session_state.rss_feeds[feed_to_delete]
                        st.success(f"✅ '{feed_to_delete}' 피드가 삭제되었습니다!")
                        st.rerun()
                    else:
                        st.warning("⚠️ 최소 하나의 RSS 피드는 유지해야 합니다.")
        else:
            st.warning("⚠️ RSS 피드를 추가해주세요.")
            selected_feeds = []
        
        st.divider()
        
        # 분야별 심층 브리핑 뉴스룸
        st.subheader("📰 분야별 심층 브리핑 뉴스룸")
        briefing_category = st.selectbox(
            "분야 선택",
            ("전체", "기술/IT", "경제/금융", "정치/사회", "과학/의학", "스포츠", "문화/연예", "국제"),
            key="briefing_category_auth"
        )
        
        submit_btn = st.button("뉴스 가져오기")

# --- 메인 로직 ---

# Gemini 모델 설정 함수 - 분야별 심층 브리핑
def get_gemini_response(text, category, key):
    try:
        genai.configure(api_key=key)
        model = genai.GenerativeModel('gemini-1.5-flash') # 빠르고 저렴한 모델 사용
        
        # 분야별 맞춤형 심층 브리핑 프롬프트
        category_prompts = {
            "전체": "다음 뉴스를 종합적으로 분석하여 핵심 내용을 3-4줄로 요약하고, 주요 시사점과 영향력을 설명해주세요.",
            "기술/IT": "다음 뉴스를 기술/IT 분야 관점에서 심층 분석해주세요. 기술적 의미, 산업 영향, 미래 전망을 포함하여 3-4줄로 설명해주세요.",
            "경제/금융": "다음 뉴스를 경제/금융 분야 관점에서 심층 분석해주세요. 경제적 영향, 시장 동향, 금융 시사점을 포함하여 3-4줄로 설명해주세요.",
            "정치/사회": "다음 뉴스를 정치/사회 분야 관점에서 심층 분석해주세요. 정책적 의미, 사회적 영향, 정치적 시사점을 포함하여 3-4줄로 설명해주세요.",
            "과학/의학": "다음 뉴스를 과학/의학 분야 관점에서 심층 분석해주세요. 과학적 의미, 연구 의의, 의학적 시사점을 포함하여 3-4줄로 설명해주세요.",
            "스포츠": "다음 뉴스를 스포츠 분야 관점에서 심층 분석해주세요. 경기 의미, 선수/팀 영향, 스포츠 산업 시사점을 포함하여 3-4줄로 설명해주세요.",
            "문화/연예": "다음 뉴스를 문화/연예 분야 관점에서 심층 분석해주세요. 문화적 의미, 산업 영향, 사회적 파급효과를 포함하여 3-4줄로 설명해주세요.",
            "국제": "다음 뉴스를 국제 분야 관점에서 심층 분석해주세요. 국제 관계, 글로벌 영향, 외교적 시사점을 포함하여 3-4줄로 설명해주세요."
        }
        
        prompt_template = category_prompts.get(category, category_prompts["전체"])
        prompt = f"{prompt_template}\n\n뉴스 내용:\n{text}"
            
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"에러 발생: {str(e)}"

# 뉴스 가져오기 버튼 클릭 시
if submit_btn:
    if not api_key:
        st.warning("⚠️ 사이드바에 Google Gemini API Key를 먼저 입력해주세요.")
    elif not selected_feeds:
        st.warning("⚠️ 가져올 RSS 피드를 최소 하나 선택해주세요.")
    else:
        all_entries = []
        feed_sources = {}
        
        # 선택된 모든 RSS 피드에서 뉴스 가져오기
        with st.spinner(f"{len(selected_feeds)}개의 RSS 피드를 불러오는 중..."):
            for feed_name in selected_feeds:
                rss_url = st.session_state.rss_feeds[feed_name]
                try:
                    feed = feedparser.parse(rss_url)
                    # feedparser의 bozo 플래그로 잘못된 RSS 피드 감지
                    if hasattr(feed, 'bozo') and feed.bozo:
                        st.warning(f"⚠️ '{feed_name}' 피드 파싱 경고: {feed.bozo_exception if hasattr(feed, 'bozo_exception') else '알 수 없는 오류'}")
                    
                    if feed and len(feed.entries) > 0:
                        # 각 엔트리에 출처 정보 추가
                        for entry in feed.entries:
                            entry['feed_source'] = feed_name
                            entry['feed_title'] = feed.feed.get('title', feed_name)
                        all_entries.extend(feed.entries)
                        feed_sources[feed_name] = feed.feed.get('title', feed_name)
                except Exception as e:
                    st.error(f"⚠️ '{feed_name}' 피드를 불러오는 중 오류: {str(e)}")
        
        if all_entries:
            # 날짜순으로 정렬 (최신순)
            try:
                from datetime import datetime
                all_entries.sort(key=lambda x: x.get('published_parsed', (1970, 1, 1)), reverse=True)
            except:
                pass
            
            st.success(f"총 {len(all_entries)}개의 뉴스를 {len(selected_feeds)}개의 피드에서 가져왔습니다.")
            
            # 출처별 통계
            if len(selected_feeds) > 1:
                st.markdown("**📊 출처별 뉴스 수:**")
                source_counts = {}
                for entry in all_entries:
                    source = entry.get('feed_source', 'Unknown')
                    source_counts[source] = source_counts.get(source, 0) + 1
                for source, count in source_counts.items():
                    st.markdown(f"- {source}: {count}개")
            
            st.divider()

            # 뉴스 아이템 반복 출력 (최신 20개만 예시로 출력, 필요시 조절 가능)
            for entry in all_entries[:20]: 
                with st.container():
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        # 출처 표시 (여러 피드를 사용할 때)
                        if len(selected_feeds) > 1:
                            feed_source = entry.get('feed_source', 'Unknown')
                            st.markdown(f"**출처:** {feed_source}")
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
                        result_key = f"result_{entry.link}_{current_category}"
                        # 저장된 결과가 있으면 표시
                        if result_key in st.session_state:
                            st.info(f"**[{current_category} 심층 브리핑]**")
                            st.write(st.session_state[result_key])
                            if st.button(f"🔄 다시 분석", key=f"reanalyze_{entry.link}"):
                                with st.spinner("Gemini가 생각 중..."):
                                    # HTML 태그가 제거된 깨끗한 텍스트를 Gemini에 전달
                                    result = get_gemini_response(f"제목: {entry.title}\n내용: {content_clean if content_clean else content}", current_category, api_key)
                                    st.session_state[result_key] = result
                                    st.rerun()
                        else:
                            if st.button(f"🤖 {current_category} 심층 분석", key=entry.link):
                                with st.spinner("Gemini가 생각 중..."):
                                    # HTML 태그가 제거된 깨끗한 텍스트를 Gemini에 전달
                                    result = get_gemini_response(f"제목: {entry.title}\n내용: {content_clean if content_clean else content}", current_category, api_key)
                                    st.session_state[result_key] = result
                                    st.rerun()
                    
                    st.divider()
        else:
            st.warning("⚠️ 선택한 RSS 피드에서 뉴스를 가져오지 못했습니다. RSS URL을 확인해주세요.")

