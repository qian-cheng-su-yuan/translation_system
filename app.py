import streamlit as st
import requests

# ==================== 【全局配置 & 样式优化】 ====================
st.set_page_config(
    page_title="基于大模型的智能翻译系统",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="collapsed"  # 默认收起侧边栏，因为我们把设置移到了下方
)

st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #007bff;
        color: white;
    }
    .result-container {
        padding: 20px;
        background-color: white;
        border-radius: 10px;
        border: 1px solid #e0e0e0;
        min-height: 400px;
    }
    </style>
    """, unsafe_allow_html=True)

# ==================== 【预设翻译风格】 ====================
STYLE_PROMPTS = {
    "默认 (专业严谨)": "请保持专业术语准确，语气简练，符合行业习惯。",
    "通俗易懂 (日常交流)": "请尽量口语化，使用自然、通俗易懂的表达方式，避免生硬的机翻感。",
    "学术论文 (正式)": "请使用正式的学术语言风格，确保专业术语的绝对准确，适合论文发表或学术交流。",
    "幽默风趣": "请以幽默风趣、轻松活泼的语调进行翻译，可以适当进行本地化处理。"
}


# ==================== 【核心后端函数】 ====================
def call_llm_api(target_lang, text, custom_prompt, temperature=0.3):
    # ⚠️ 建议在实际部署时将 API_KEY 放入环境变量或 .streamlit/secrets.toml 中
    API_KEY = "sk-7a6e75a6cb664386b7323726abfbea66"
    API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    MODEL_NAME = "qwen-plus"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }

    # 根据是否启用了风格来组合最终的系统提示词
    sys_content = f"你是一个专业的智能翻译助手。任务：将用户提供的文本翻译为{target_lang}。"
    if custom_prompt:
        sys_content += f" 要求：{custom_prompt}"

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": sys_content},
            {"role": "user", "content": text}
        ],
        "temperature": temperature
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        res_data = response.json()
        return res_data.get('choices', [{}])[0].get('message', {}).get('content', "❌ API 返回格式异常")
    except Exception as e:
        return f"❌ 翻译失败。错误详情: {str(e)}"


def translate_code_optimized(code_text, target_lang, custom_prompt):
    system_instruction = (
        f"你是一个代码专家。请将以下代码中的‘注释部分’和‘字符串说明’翻译成{target_lang}。"
        "严禁修改任何代码逻辑、变量名、库导入或语法结构。保持代码缩进完整。"
    )
    if custom_prompt:
        system_instruction += f" 附加要求：{custom_prompt}"

    return call_llm_api(target_lang, code_text, system_instruction, temperature=0.1)


# ==================== 【Streamlit 界面布局】 ====================
def main():
    st.title("🌐 基于大模型的智能翻译系统")
    st.markdown("---")

    # 利用 st.container 分离“视觉位置”和“代码执行顺序”
    # 我们先声明主区域和底部设置区域的容器
    main_area = st.container()
    st.markdown("<br><br>", unsafe_allow_html=True)  # 增加一点垂直间距
    settings_area = st.container()

    # ---------------- ⚙️ 底部设置区域 (先执行代码获取参数) ----------------
    with settings_area:
        st.subheader("⚙️ 系统设置 (System Settings)")
        st.info("💡 **提示：** 翻译前请在此调整目标语言和期望的翻译风格。系统会自动识别代码并启用代码保护模式。")

        # 将设置分为三列显示，更加美观
        col_set1, col_set2, col_set3 = st.columns(3)

        with col_set1:
            target_lang = st.selectbox(
                "🚩 目标语言",
                ["中文", "English", "日本語", "한국어", "Deutsch", "Français"],
                index=0
            )

        with col_set2:
            # 风格开关与选择器
            use_style = st.toggle("✨ 启用特定的翻译风格", value=True)
            if use_style:
                selected_style = st.selectbox("🎭 选择翻译风格", list(STYLE_PROMPTS.keys()))
                custom_prompt = STYLE_PROMPTS[selected_style]
            else:
                st.caption("已关闭风格预设，将使用基础翻译模式。")
                custom_prompt = ""

        with col_set3:
            temp_val = st.slider("🌡️ 模型发散度 (Temperature)", 0.0, 1.0, 0.3, 0.1,
                                 help="值越低翻译越保守严谨，值越高语言越丰富多样。")

    # ---------------- 🚀 主操作区域 (后执行代码，渲染在页面上方) ----------------
    with main_area:
        col1, col2 = st.columns(2, gap="large")

        with col1:
            st.subheader("📥 输入区域")
            input_text = st.text_area(
                "请粘贴文本或代码段：",
                placeholder="支持 Python, Java, JS 等代码注释翻译或长文本翻译...\n\n请在下方【系统设置】中选择目标语言和风格。",
                height=400,
                label_visibility="collapsed"
            )

            btn = st.button("🚀 开始翻译")

        with col2:
            st.subheader("📤 翻译结果")

            if btn and input_text:
                code_keywords = ['def ', 'import ', 'class ', '{', '}', ';', 'public ', 'void']
                is_code = any(key in input_text for key in code_keywords)

                with st.spinner(f'正在以【{selected_style if use_style else "基础模式"}】翻译中...'):
                    if is_code:
                        st.toast("检测到编程语言，已启用代码保护翻译模式", icon="🛡️")
                        result = translate_code_optimized(input_text, target_lang, custom_prompt)
                        st.code(result, language='python' if 'def' in input_text else None)
                    else:
                        st.toast("正在进行全文自然语言翻译", icon="📝")
                        result = call_llm_api(target_lang, input_text, custom_prompt, temp_val)
                        st.markdown(f'<div class="result-container">{result}</div>', unsafe_allow_html=True)

                    st.download_button(
                        label="📥 下载结果",
                        data=result,
                        file_name=f"translated_{target_lang}.txt",
                        mime="text/plain"
                    )
            elif btn and not input_text:
                st.warning("⚠️ 请先在左侧输入需要翻译的内容！")
            else:
                st.markdown(
                    f'<div class="result-container" style="color:#888;">等待输入内容...<br><br>当前设置：翻译为 <b>{target_lang}</b></div>',
                    unsafe_allow_html=True)


if __name__ == "__main__":
    main()