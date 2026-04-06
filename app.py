import streamlit as st
from openai import OpenAI

# ==========================================
# 1. 页面设置与状态初始化
# ==========================================
st.set_page_config(page_title="AI 文学批评沙盒", page_icon="📖", layout="wide")
st.title("🎭 AI 多智能体文学批评沙盒 ")
st.markdown(
    "上传任意文学片段，观察两位 AI 评论家如何互相诘问。在自由辩论阶段，您可以随时作为主持人介入引导，并自由决定研讨的轮次。")

# 初始化所有的 Session State
if "stage" not in st.session_state:
    st.session_state.stage = "init"  # 状态机：init -> running_initial -> debate -> ended
if "history" not in st.session_state:
    st.session_state.history = []  # 存储所有的对话消息
if "last_b_reply" not in st.session_state:
    st.session_state.last_b_reply = ""
if "text_input" not in st.session_state:
    st.session_state.text_input = ""

# 侧边栏配置 API Key 和 流派
with st.sidebar:
    st.header("⚙️ 设置")
    api_key = st.text_input("请输入您的 SiliconFlow API Key:", type="password")
    st.markdown(
        "🎁 **获取方法**：\n1. 点击 [注册 SiliconFlow](https://cloud.siliconflow.cn/account/ak)\n2. 生成 API 密钥并粘贴到上方\n3. 本系统调用 Qwen2.5 开源模型，可直接使用")

    st.divider()
    critic_a_role = st.selectbox("Critic A (控方) 流派:",
                                 ["文本细读/形式主义", "精神分析派", "马克思主义批评", "新历史主义"])
    critic_b_role = st.selectbox("Critic B (辩方) 流派:",
                                 ["解构主义/怀疑论", "女性主义批评", "后殖民主义", "读者反应批评"])

# 初始化大模型 Client
client = None
if api_key:
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.siliconflow.cn/v1"
    )


# ==========================================
# 2. 核心大模型调用函数
# ==========================================
def call_agent(role_prompt, user_prompt):
    response = client.chat.completions.create(
        model="Qwen/Qwen2.5-7B-Instruct",
        messages=[
            {"role": "system", "content": role_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.7
    )
    return response.choices[0].message.content


# 设置全局角色提示词
sys_A = f"你是一位极其严谨的文学评论家，你的学术流派是：{critic_a_role}。你倾向于寻找文本中确凿的证据、深层的心理动机或阶级结构。你的回答需要富有学术深度且切中要害。"
sys_B = f"你是一位极具批判性的文学评论家，你的学术流派是：{critic_b_role}。你倾向于解构文本的表面逻辑，寻找矛盾、偏见和视角的不可靠性。你的回答需要一针见血且富有颠覆性。"

# ==========================================
# 3. 交互阶段：初始化输入
# ==========================================
if st.session_state.stage == "init":
    text_input = st.text_area("📄 请在此粘贴文学文本片段（如莫里森的《宣叙调》段落）：", height=200)

    if st.button("🚀 开始学术研讨", type="primary"):
        if not api_key:
            st.error("请先在左侧输入 API Key！")
            st.stop()
        if not text_input:
            st.warning("请提供用于分析的文学文本！")
            st.stop()

        # 保存状态并流转到自动生成初始辩论的阶段
        st.session_state.text_input = text_input
        st.session_state.stage = "running_initial"
        st.rerun()

# ==========================================
# 4. 交互阶段：自动运行第一幕与第二幕
# ==========================================
if st.session_state.stage == "running_initial":
    st.subheader("📌 第一幕：基础质询 (Foundation Q&A)")

    with st.spinner(f"Critic B ({critic_b_role}) 正在构思尖锐的基础问题..."):
        prompt_b_ask = f"阅读以下文本：\n\n{st.session_state.text_input}\n\n请针对文本的事实模糊性、角色动机或叙事漏洞，向另一位学者提出 3 个极具挑战性的基础问题。"
        b_questions = call_agent(sys_B, prompt_b_ask)
        st.session_state.history.append(
            {"role": "user", "avatar": "🔴", "name": f"Critic B ({critic_b_role})", "content": b_questions,
             "phase": "第一幕"})

    with st.spinner(f"Critic A ({critic_a_role}) 正在解答..."):
        prompt_a_answer = f"阅读以下文本：\n\n{st.session_state.text_input}\n\n另一位学者提出了以下问题：\n{b_questions}\n\n请运用你的学术视角逐一进行严密的解答。"
        a_answers = call_agent(sys_A, prompt_a_answer)
        st.session_state.history.append(
            {"role": "assistant", "avatar": "🔵", "name": f"Critic A ({critic_a_role})", "content": a_answers,
             "phase": "第一幕"})

    st.subheader("⚔️ 第二幕：反向诘问 (Counter-Interrogation)")
    with st.spinner(f"Critic A ({critic_a_role}) 正在寻找对方的逻辑漏洞..."):
        prompt_a_ask = f"基于你刚才的回答和对方的提问思路，请指出对方视角的盲区，并提出 2 个尖锐的反问逼对方表态。"
        a_counter = call_agent(sys_A, prompt_a_ask)
        st.session_state.history.append(
            {"role": "assistant", "avatar": "🔵", "name": f"Critic A ({critic_a_role})", "content": a_counter,
             "phase": "第二幕"})

    with st.spinner(f"Critic B ({critic_b_role}) 正在防御并反击..."):
        prompt_b_answer = f"阅读以下文本：\n\n{st.session_state.text_input}\n\n对方提出了以下反问：\n{a_counter}\n\n请运用你的学术视角进行强力反驳。"
        b_counter_answers = call_agent(sys_B, prompt_b_answer)
        st.session_state.history.append(
            {"role": "user", "avatar": "🔴", "name": f"Critic B ({critic_b_role})", "content": b_counter_answers,
             "phase": "第二幕"})

    # 记录 B 的最后一次回复，供自由辩论使用
    st.session_state.last_b_reply = b_counter_answers
    st.session_state.stage = "debate"
    st.rerun()

# ==========================================
# 5. 交互阶段：渲染历史对话与控制自由辩论
# ==========================================
if st.session_state.stage in ["debate", "ended"]:
    # 渲染之前所有的聊天记录
    current_phase = ""
    for msg in st.session_state.history:
        if msg.get("phase") and msg["phase"] != current_phase:
            current_phase = msg["phase"]
            st.markdown(f"### {current_phase}")

        with st.chat_message(msg["role"], avatar=msg["avatar"]):
            st.markdown(f"**{msg['name']}**:\n\n{msg['content']}")

    # ========================================
    # 自由辩论控制面板
    # ========================================
    if st.session_state.stage == "debate":
        st.divider()
        st.markdown("### 🔥 第三幕：终局自由辩论 (等待指令...)")

        # 按钮控制区：控制 AI 自动推演或结束
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🤖 AI 自动进行下一轮对抗", use_container_width=True):
                st.session_state.action = "auto_round"
                st.rerun()
        with col2:
            if st.button("🛑 结束学术研讨", use_container_width=True, type="secondary"):
                st.session_state.stage = "ended"
                st.rerun()

        # 人类干预输入框：如果在这里输入，优先触发人类干预回合
        human_input = st.chat_input("👨‍🏫 作为 Moderator 介入引导，输入你的问题或反驳...")
        if human_input:
            st.session_state.action = "human_intervention"
            st.session_state.human_prompt = human_input
            st.rerun()

# ==========================================
# 6. 后台动作执行：处理自由辩论中的发帖逻辑
# ==========================================
if st.session_state.stage == "debate" and "action" in st.session_state:
    action = st.session_state.action
    del st.session_state.action  # 消费掉 action 标志位

    # 情景 A：AI 自动对抗下一轮
    if action == "auto_round":
        with st.spinner("自由辩论 - Critic A 正在构思..."):
            prompt_A = f"基于目前的辩论局势，结合文本：\n{st.session_state.text_input}\n针对对方的最新论点，揭露其核心逻辑谬误。字数控制在200字左右。\n对方刚刚说：\n{st.session_state.last_b_reply}"
            round_a = call_agent(sys_A, prompt_A)
            st.session_state.history.append(
                {"role": "assistant", "avatar": "🔵", "name": f"Critic A ({critic_a_role})", "content": round_a,
                 "phase": "自由辩论"})

        with st.spinner("自由辩论 - Critic B 正在构思..."):
            prompt_B = f"基于目前的辩论局势，结合文本：\n{st.session_state.text_input}\n解构对方的最新论点，指出其视角的局限性。字数控制在200字左右。\n对方刚刚说：\n{round_a}"
            round_b = call_agent(sys_B, prompt_B)
            st.session_state.history.append(
                {"role": "user", "avatar": "🔴", "name": f"Critic B ({critic_b_role})", "content": round_b,
                 "phase": "自由辩论"})
            st.session_state.last_b_reply = round_b
        st.rerun()

    # 情景 B：人类主持人介入
    elif action == "human_intervention":
        human_prompt = st.session_state.human_prompt
        # 将人类发言加入展示列表
        st.session_state.history.append(
            {"role": "human", "avatar": "👨‍🏫", "name": "Human Moderator (您)", "content": human_prompt,
             "phase": "自由辩论"})

        with st.spinner("Critic A 正在回应主持人的引导..."):
            prompt_A = f"结合文本：\n{st.session_state.text_input}\n【注意：人类主持人介入并提出了引导/质疑】：\n{human_prompt}\n请结合你的流派视角做出回应，并基于此向另一位学者发起挑战。字数控制在200字左右。"
            round_a = call_agent(sys_A, prompt_A)
            st.session_state.history.append(
                {"role": "assistant", "avatar": "🔵", "name": f"Critic A ({critic_a_role})", "content": round_a,
                 "phase": "自由辩论"})

        with st.spinner("Critic B 正在回应..."):
            prompt_B = f"结合文本：\n{st.session_state.text_input}\n针对主持人刚刚的引导以及对方的回应：\n{round_a}\n请彻底解构对方的论点，指出其视角的局限性。字数控制在200字左右。"
            round_b = call_agent(sys_B, prompt_B)
            st.session_state.history.append(
                {"role": "user", "avatar": "🔴", "name": f"Critic B ({critic_b_role})", "content": round_b,
                 "phase": "自由辩论"})
            st.session_state.last_b_reply = round_b
        st.rerun()

# ==========================================
# 7. 研讨结束状态
# ==========================================
if st.session_state.stage == "ended":
    st.success("🎉 学术研讨已结束！上方为完整的对话记录。")
    if st.button("🔄 重置沙盒，开启新实验", type="primary"):
        # 清空所有状态并重绘
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()