#该代码复制到python之后，使用终端打开运行，之后在浏览器输入相应的网址即可。http://localhost:5001（或 http://127.0.0.1:5001）
#将源文件放在桌面，然后用终端打开 cd /d D:\系统默认\桌面   python steering_wheel_analysis.py
import pandas as pd
import plotly.express as px
from flask import Flask, render_template_string
import socket
import logging

# 配置日志（便于调试）
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 初始化Flask应用
app = Flask(__name__)

# -------------------------- 1. 最新原始数据（完全替换为用户提供的版本） --------------------------
data = {
    "品牌": [
        "Asetek", "Conspit", "Conspit", "Conspit", "Cubecontrol",
        "Fanatec", "Logitech", "MOZA", "MOZA", "MOZA", "MOZA", "MOZA",
        "MOZA", "MOZA", "MOZA", "simagic", "simagic", "simagic", "simagic"
    ],
    "名称": [
        "La Prima", "H.AO", "MAX 01", "PW1", "Fpro",
        "Podium Steering", "RS50", "KS", "VGS", "FSR2", "GS", "CS V2P",
        "ES", "KS Pro", "CS Pro", "GTS", "?", "Neo-X", "FX Pro"
    ],
    "换挡拨片X距离": [
        "30-36mm", "23.5-33.5mm", "/", "/", "31.5-48mm",
        "28mm", "35mm", "33mm", "31-34mm", "20mm", "30mm", "23mm",
        "31.5mm", "29-34mm", "27mm", "21.5mm", "30.5-34.5mm", "26-31mm", "/"
    ],
    "换挡拨片Z距离": [
        "37mm", "49mm", "/", "/", "28-32mm",
        "45mm", "36.5mm", "21mm", "38mm", "41.2mm", "43.5mm", "43mm",
        "26.5mm", "31.5mm", "48.5mm", "30mm", "39mm", "52.5mm", "/"
    ],
    "离合拨片X距离": [
        "/", "35mm", "/", "/", "38-50mm",
        "35mm", "/", "33mm", "31-34mm", "21-23mm", "32mm", "25.5mm",
        "/", "31-39mm", "32mm", "/", "34-40mm", "33mm", "/"
    ],
    "离合拨片Z距离": [
        "/", "52mm", "/", "/", "49.5mm",
        "58mm", "/", "22mm", "38mm", "40mm", "45mm", "43mm",
        "/", "36mm", "50mm", "/", "39mm", "60.5mm", "/"
    ],
    "第三拨片X距离": [
        "/", "35mm", "/", "/", "/",
        "55mm", "/", "/", "/", "26-28mm", "/", "/",
        "/", "/", "/", "/", "/", "/", "/"
    ],
    "第三拨片Z距离": [
        "/", "27mm", "/", "/", "/",
        "45mm", "/", "/", "/", "44mm", "/", "/",
        "/", "/", "/", "/", "/", "/", "/"
    ]
}

# -------------------------- 2. 核心函数（适配新数据） --------------------------
def get_num(s):
    """
    提取字符串中的数值（适配用户提供的原始逻辑，增强鲁棒性）
    :param s: 原始字符串（如"30-36mm"、"23.5mm"、"/"）
    :return: 提取后的数值（范围值返回平均值，无效值返回None）
    """
    if pd.isna(s) or s in ["/", "", "?"]:
        return None
    # 统一处理：移除mm单位、去除首尾空格
    s = str(s).replace("mm", "").strip()
    # 处理范围值（如30-36、23.5-33.5）
    if "-" in s:
        try:
            a, b = s.split("-")
            return round((float(a) + float(b)) / 2, 2)
        except (ValueError, TypeError):
            logging.warning(f"无法解析范围值：{s}")
            return None
    # 处理单值（如28、36.5）
    try:
        return round(float(s), 2)
    except (ValueError, TypeError):
        logging.warning(f"无法解析数值：{s}")
        return None

def load_and_process_data():
    """加载并处理数据（完全适配用户提供的字段命名）"""
    # 转换为DataFrame
    df = pd.DataFrame(data)
    
    # 计算数值列（完全使用用户指定的列名：换挡X、换挡Z、离合X、离合Z、第三X、第三Z）
    df["换挡X"] = df["换挡拨片X距离"].apply(get_num)
    df["换挡Z"] = df["换挡拨片Z距离"].apply(get_num)
    df["离合X"] = df["离合拨片X距离"].apply(get_num)
    df["离合Z"] = df["离合拨片Z距离"].apply(get_num)
    df["第三X"] = df["第三拨片X距离"].apply(get_num)
    df["第三Z"] = df["第三拨片Z距离"].apply(get_num)
    
    return df

def create_interactive_chart(df):
    """创建交互式散点图（稳定版：突出KS Pro/CS Pro + 显示品牌+名称）"""
    import plotly.graph_objects as go

    fig = go.Figure()
    key_models = ["KS Pro", "CS Pro"]

    # 1. 换挡拨片
    shift_df = df.dropna(subset=["换挡X", "换挡Z"])
    if len(shift_df) > 0:
        fig.add_trace(go.Scatter(
            x=shift_df["换挡X"],
            y=shift_df["换挡Z"],
            mode="markers",
            name="换挡拨片",
            marker=dict(
                color="#1f77b4",
                size=[15 if name in key_models else 10 for name in shift_df["名称"]],
                line=dict(
                    color="black",
                    width=[3 if name in key_models else 0 for name in shift_df["名称"]]
                )
            ),
            # 拼接品牌+名称
            hovertext=shift_df.apply(lambda row: f"{row['品牌']} {row['名称']}", axis=1)
        ))

    # 2. 离合拨片
    clutch_df = df.dropna(subset=["离合X", "离合Z"])
    if len(clutch_df) > 0:
        fig.add_trace(go.Scatter(
            x=clutch_df["离合X"],
            y=clutch_df["离合Z"],
            mode="markers",
            name="离合拨片",
            marker=dict(
                color="#d62728",
                symbol="square",
                size=[15 if name in key_models else 10 for name in clutch_df["名称"]],
                line=dict(
                    color="black",
                    width=[3 if name in key_models else 0 for name in clutch_df["名称"]]
                )
            ),
            hovertext=clutch_df.apply(lambda row: f"{row['品牌']} {row['名称']}", axis=1)
        ))

    # 3. 第三拨片
    third_df = df.dropna(subset=["第三X", "第三Z"])
    if len(third_df) > 0:
        fig.add_trace(go.Scatter(
            x=third_df["第三X"],
            y=third_df["第三Z"],
            mode="markers",
            name="第三拨片",
            marker=dict(
                color="#2ca02c",
                symbol="triangle-up",
                size=[15 if name in key_models else 10 for name in third_df["名称"]],
                line=dict(
                    color="black",
                    width=[3 if name in key_models else 0 for name in third_df["名称"]]
                )
            ),
            hovertext=third_df.apply(lambda row: f"{row['品牌']} {row['名称']}", axis=1)
        ))

    # 基础样式
    fig.update_layout(
        title="方向盘拨片距离对比（重点：KS Pro/CS Pro）",
        xaxis_title="拨片X距离 (mm)",
        yaxis_title="拨片Z距离 (mm)",
        template="plotly_white",
        width=900,
        height=600
    )

    return fig.to_html(full_html=False)

def get_available_port(start_port=5001):
    """自动获取可用端口（减少竞态条件）"""
    port = start_port
    max_port = 6000
    while port < max_port:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.1)
            if s.connect_ex(('localhost', port)) != 0:
                # 二次确认端口可用
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s2:
                    if s2.connect_ex(('localhost', port)) != 0:
                        return port
        port += 1
    raise Exception(f"{start_port}-{max_port}端口均被占用，请手动释放")

# -------------------------- 3. Flask路由与页面模板 --------------------------
html_template = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>方向盘换档拨片距离分析</title>
    <style>
        body {font-family: Arial, sans-serif; margin: 20px;}
        .container {max-width: 1200px; margin: 0 auto; text-align: center;}
        h1 {color: #2c3e50;}
    </style>
</head>
<body>
    <div class="container">
        <h1>方向盘拨片距离对比分析</h1>
        {{ chart_html|safe }}
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    """主页路由（细化异常捕获）"""
    try:
        # 加载并处理数据
        df = load_and_process_data()
        logging.info(f"数据加载成功，共{len(df)}条记录，有效换挡拨片数据{len(df.dropna(subset=['换挡X', '换挡Z']))}条")
    except Exception as e:
        logging.error(f"数据加载失败：{str(e)}")
        chart_html = """
        <div style='text-align:center; color: #dc3545;'>
            <h2>数据加载失败</h2>
            <p>请检查原始数据格式或查看日志详情</p>
        </div>
        """
        return render_template_string(html_template, chart_html=chart_html)
    
    try:
        # 生成图表
        chart_html = create_interactive_chart(df)
    except Exception as e:
        logging.error(f"图表生成失败：{str(e)}")
        chart_html = """
        <div style='text-align:center; color: #dc3545;'>
            <h2>图表生成失败</h2>
            <p>请检查数据格式或图表配置</p>
        </div>
        """
    
    return render_template_string(html_template, chart_html=chart_html)

# -------------------------- 4. 启动应用 --------------------------
if __name__ == '__main__':
    try:
        # 获取可用端口
        port = get_available_port()
        # 获取本机局域网IP
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        
        # 打印访问信息
        print("="*60)
        print("✅ 方向盘拨片分析应用启动成功！")
        print(f"🌐 本机访问地址：http://localhost:{port}")
        print(f"🌐 局域网访问地址：http://{local_ip}:{port}")
        print("="*60)
        
        # 启动Flask服务
        app.run(debug=False, use_reloader=False, host='0.0.0.0', port=port)
    except Exception as e:
        logging.error(f"应用启动失败：{str(e)}")
        print(f"❌ 启动失败：{str(e)}")
