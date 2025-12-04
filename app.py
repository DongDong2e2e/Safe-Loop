import streamlit as st
import os
import uuid
from datetime import datetime
from langchain_core.messages import HumanMessage, AIMessage
from agent_graph import app  # 컴파일된 LangGraph 앱 임포트

# --- 페이지 설정 ---
st.set_page_config(page_title="Safe-Loop", page_icon="🛡️", layout="wide")

# --- 세션 상태 초기화 ---
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.agent_activated = False

# --- UI 렌더링 ---
st.title("🛡️ Safe-Loop: 스마트 제조 AI 안전 관제 시스템")

# 사이드바
with st.sidebar:
    st.header("⚙️ 시스템 설정")
    # API 키 입력란은 남겨두지만, 현재 Mock 코드는 API 키를 사용하지 않음
    openai_api_key = st.text_input("OpenAI API Key", type="password", help="현재는 Mock 데이터로 동작합니다.")
    
    if st.button("🚀 시스템 활성화", use_container_width=True):
        st.session_state.messages = []
        st.session_state.agent_activated = True
        with st.spinner("🔮 일일 위험 예지 에이전트를 가동합니다..."):
            # LangGraph 실행을 위한 설정
            config = {"configurable": {"thread_id": st.session_state.session_id}}
            
            # 초기 메시지 없이 호출하여 forecasting_node 부터 실행
            # HumanMessage를 보내야 다음 단계로 진행되므로, 초기화 후 첫 단계는 safetyeye로 바로 넘어감
            # 따라서, 여기서는 초기 메시지만 표시
            initial_message = AIMessage(content="안녕하세요! Safe-Loop 시스템이 활성화되었습니다. 오늘의 위험 예측을 시작합니다.")
            st.session_state.messages.append(initial_message)
            
            # Forecasting Agent 실행
            try:
                # LangGraph는 입력 스트림을 받아야 하므로, 첫 단계 트리거를 위한 가짜 입력을 제공
                inputs = [HumanMessage(content="시스템 시작")] 
                for event in app.stream(inputs, config, stream_mode="values"):
                    if "messages" in event:
                        agent_message = event["messages"][-1]
                        st.session_state.messages.append(agent_message)
            except Exception as e:
                st.error(f"에이전트 실행 중 오류 발생: {e}")

# 메인 화면
col1, col2 = st.columns([0.6, 0.4])

with col1:
    st.header("📹 실시간 CCTV")
    st.image("https://via.placeholder.com/800x600.png?text=CCTV+Feed+(Placeholder)", caption="CCTV 화면 (플레이스홀더)")
    
    # 위험 감지 시 경고 표시
    if any("🚨 위험 감지!" in m.content for m in st.session_state.messages if isinstance(m, AIMessage)):
        st.error("🔴 경고: 위험 상황이 감지되었습니다! 즉시 현장을 확인하세요!", icon="🚨")

with col2:
    st.header("💬 에이전트 상태")
    chat_container = st.container(height=500)

    # 채팅 기록 표시
    with chat_container:
        for message in st.session_state.messages:
            role = "user" if isinstance(message, HumanMessage) else "assistant"
            with st.chat_message(role):
                st.markdown(message.content)

# 채팅 입력
if st.session_state.agent_activated:
    prompt = st.chat_input("CCTV 상황을 텍스트로 입력하세요 (예: 작업자 안전모 미착용)")
    if prompt:
        # 사용자 입력 메시지 추가 및 표시
        st.session_state.messages.append(HumanMessage(content=prompt))
        with chat_container:
            with st.chat_message("user"):
                st.markdown(prompt)

        # SafetyEye 에이전트 실행
        with st.spinner("👁️ 감시 에이전트가 CCTV를 분석 중입니다..."):
            config = {"configurable": {"thread_id": st.session_state.session_id}}
            try:
                inputs = [HumanMessage(content=prompt)]
                for event in app.stream(inputs, config, stream_mode="values"):
                    if "messages" in event:
                        agent_message = event["messages"][-1]
                        # 중복 메시지 방지
                        if agent_message.content not in [m.content for m in st.session_state.messages]:
                            st.session_state.messages.append(agent_message)
                
                # UI 즉시 새로고침
                st.rerun()

            except Exception as e:
                st.error(f"에이전트 실행 중 오류 발생: {e}")
else:
    st.info("사이드바에서 '시스템 활성화' 버튼을 눌러 Safe-Loop 에이전트를 시작하세요.")
