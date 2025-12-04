import os
import pandas as pd
from typing import TypedDict, Annotated, List
import operator
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI

# --- 에이전트 상태 정의 ---
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]
    risk_level: str
    current_action: str
    report: str

# --- Mock LLM/Tools (API Key 없이 테스트하기 위함) ---
def mock_forecasting_llm(history: pd.DataFrame) -> str:
    """과거 사고 이력을 기반으로 오늘의 위험을 예측하는 Mock 함수"""
    if "끼임" in history["accident_type"].values:
        return "오늘의 예상 위험: 과거 '끼임' 사고가 빈번했습니다. 컨베이어 벨트 및 프레스 기계 작업 시 각별한 주의가 필요합니다."
    return "오늘의 예상 위험: 특이사항 없음. 모든 작업에서 기본 안전 수칙을 준수하세요."

def mock_safetyeye_llm(image_desc: str, rules: str) -> str:
    """CCTV 영상(텍스트 묘사)과 안전 규정을 바탕으로 위험을 판단하는 Mock 함수"""
    if "안전모 미착용" in image_desc:
        return "🚨 위험 감지! 작업자가 안전모를 착용하지 않았습니다. 즉시 작업을 중지시키고 안전모를 착용하도록 조치 바랍니다."
    if "지게차" in image_desc and "보행자" in image_desc:
        return "🚨 위험 감지! 지게차 이동 경로에 보행자가 있습니다. 충돌 위험이 높습니다."
    return "✅ 정상 상태입니다. 모든 작업자가 안전 규정을 준수하고 있습니다."

def mock_audit_llm(details: str) -> str:
    """감지된 위험에 대한 보고서를 생성하는 Mock 함수"""
    report = f"""
    **사고 예방 감사 보고서**

    - **감지 시간:** {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}
    - **위험 유형:** 안전 규정 위반
    - **상세 내용:** {details}
    - **권고 조치:** 해당 작업자에 대한 즉각적인 시정 조치 및 재발 방지를 위한 특별 안전 교육 실시.
    - **상태:** 조치 대기 중
    """
    return report

# --- 에이전트 노드(Node) 정의 ---

def forecasting_node(state: AgentState):
    """
    [Node 1: Forecasting Agent]
    과거 사고 이력(CSV)을 분석하여 오늘의 잠재적 위험을 예측합니다.
    """
    print("--- 🔮 예지 에이전트 실행 ---")
    try:
        history_df = pd.read_csv('data/accident_history.csv')
        forecast = mock_forecasting_llm(history_df)
        # 실제 구현 시: forecast = llm.invoke(f"다음 사고 이력을 분석해서 오늘 가장 주의해야 할 위험을 예측해줘:\n\n{history_df.to_string()}")
    except FileNotFoundError:
        forecast = "사고 이력 파일을 찾을 수 없습니다. 'data_generator.py'를 먼저 실행해주세요."
    
    message = AIMessage(content=forecast)
    return {"messages": [message], "risk_level": forecast}

def safetyeye_node(state: AgentState):
    """
    [Node 2: SafetyEye Agent]
    실시간 입력(CCTV 묘사)과 안전 규정을 바탕으로 실제 위험 발생 여부를 판단합니다.
    """
    print("--- 👁️ 감시 에이전트 실행 ---")
    last_message = state["messages"][-1]
    cctv_input = last_message.content

    try:
        with open('data/safety_rules.txt', 'r', encoding='utf-8') as f:
            rules = f.read()
        
        # Vision 기능은 텍스트 시뮬레이션으로 대체
        analysis_result = mock_safetyeye_llm(cctv_input, rules)
        # 실제 구현 시: 
        # vision_llm = ChatOpenAI(model="gpt-4o")
        # message = HumanMessage(content=[
        #     {"type": "text", "text": f"이 이미지에서 다음 안전규정에 위배되는 사항이 있는지 찾아줘:\n{rules}"},
        #     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}},
        # ])
        # analysis_result = vision_llm.invoke([message]).content
    except Exception as e:
        analysis_result = f"오류 발생: {e}"

    message = AIMessage(content=analysis_result)
    return {"messages": [message], "current_action": analysis_result}

def audit_node(state: AgentState):
    """
    [Node 3: Audit Agent]
    감지된 위험 상황에 대한 공식적인 보고서를 작성합니다.
    """
    print("--- 📝 리포팅 에이전트 실행 ---")
    risk_details = state["current_action"]
    report_text = mock_audit_llm(risk_details)
    # 실제 구현 시: report_text = llm.invoke(f"다음 위험 상황에 대한 감사 보고서를 작성해줘: {risk_details}")
    
    message = AIMessage(content=report_text)
    return {"messages": [message], "report": report_text}

# --- 조건부 엣지(Conditional Edge) 로직 ---
def decide_next_step(state: AgentState):
    """
    SafetyEye의 판단 결과에 따라 다음 단계를 결정합니다.
    위험이 감지되면 Audit으로, 아니면 종료합니다.
    """
    print("--- 🚦 분기 결정 ---")
    if "위험 감지" in state["current_action"]:
        return "audit"
    else:
        return END

# --- 그래프(Graph) 구성 ---
workflow = StateGraph(AgentState)

# 노드 추가
workflow.add_node("forecasting", forecasting_node)
workflow.add_node("safetyeye", safetyeye_node)
workflow.add_node("audit", audit_node)

# 엣지 연결
workflow.set_entry_point("forecasting")
workflow.add_edge("forecasting", "safetyeye")
workflow.add_conditional_edges(
    "safetyeye",
    decide_next_step,
    {
        "audit": "audit",
        END: END
    }
)
workflow.add_edge("audit", END)

# 그래프 컴파일
app = workflow.compile()
print("✅ LangGraph 에이전트 워크플로우 컴파일 완료")
