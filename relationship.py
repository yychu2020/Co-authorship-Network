#conda activate ase_env
#cd D:\BaiduSyncdisk\科研时评\pic\科研关系图
#python relationship.py
#论文作者出现次数大于8，or 合作次数大于一个数
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import itertools
from collections import Counter
import os
from adjustText import adjust_text

# --- 1. 数据加载 ---
# 这里保留您的原始读取逻辑，如果文件不存在则报错
xls_path = 'savedrecs1.xls' # 请确保文件在当前目录下
if os.path.exists(xls_path):
    try:
        df_f = pd.read_excel(xls_path, usecols='F')
        series_f = df_f.iloc[:, 0].astype(str).str.strip()
        data = series_f.dropna().tolist()
    except Exception as e:
        print(f"读取文件出错: {e}")
        data = []
else:
    # 如果文件不存在，使用模拟数据演示
    print("未找到文件，使用模拟数据演示逻辑...")
    data = [
        "Wang, Yidi; Liu, Hongxu; Qi, Jun",
        "Wang, Yidi; Liu, Hongxu",
        "Wang, Yidi; Qi, Jun; Du, Yadong", # Du Yadong 发文少，会被过滤
        "Qi, Jun; Fan, Yameng",
        "Wang, Yidi; Liu, Hongxu; Qi, Jun",
        "Wang, Yidi; Liu, Hongxu", # 增加 Wang 和 Liu 的权重
        "Qi, Jun; Others", # 增加 Qi 的权重
        "Qi, Jun; Others2"
    ]

df = pd.DataFrame(data, columns=['Author Full Names'])

# --- 2. 核心逻辑修改：先筛选节点，再建立边 ---

# (1) 第一遍扫描：计算所有节点的权重（发文量）
all_node_weights = Counter()
for authors_str in df['Author Full Names']:
    if pd.isna(authors_str): continue
    authors = [a.strip() for a in authors_str.split(';') if a.strip()]
    for author in authors:
        all_node_weights[author] += 1

# (2) 设定节点阈值：文章数 < node_threshold 不放进图里
node_threshold = 10
valid_nodes = {author for author, count in all_node_weights.items() if count >= node_threshold}

print(f"总作者数: {len(all_node_weights)}")
print(f"发文量 >= {node_threshold} 的作者数: {len(valid_nodes)}")
print("保留的作者:", valid_nodes)

# (3) 第二遍扫描：仅在保留的节点之间建立边
edge_list = []
filtered_node_weights = {n: all_node_weights[n] for n in valid_nodes}

for authors_str in df['Author Full Names']:
    if pd.isna(authors_str): continue
    authors = [a.strip() for a in authors_str.split(';') if a.strip()]
    
    # 关键步骤：只保留在 valid_nodes 中的作者
    valid_authors_in_paper = [a for a in authors if a in valid_nodes]
    
    # 生成边 (仅当这篇论文里至少有2个符合要求的作者时)
    if len(valid_authors_in_paper) > 1:
        combinations = list(itertools.combinations(sorted(valid_authors_in_paper), 2))
        edge_list.extend(combinations)

# 计算边权重
edge_counts = Counter(edge_list)

# --- 3. 构建图形 ---
G = nx.Graph()

# 添加节点 (确保即使没有共著关系的达标作者也能显示，如果需要的话)
for node in valid_nodes:
    G.add_node(node, weight=filtered_node_weights[node])

# 添加边 (可以设置边的阈值，这里设为1表示只要有合作就连线)
edge_threshold = 1 
for (u, v), weight in edge_counts.items():
    if weight >= edge_threshold:
        G.add_edge(u, v, weight=weight)

# --- 4. 绘图 (高级版：标签自动避让) ---
plt.figure(figsize=(20, 20))  # 保持大画布

# 1. 布局 (保持分散)
pos = nx.spring_layout(G, k=3.0, iterations=100, seed=42, scale=2)

# 2. 准备绘图参数
# 节点大小
node_sizes = [filtered_node_weights.get(node, 1) * 120 for node in G.nodes()]

# 边粗细
edges = G.edges()
if edges:
    weights = [G[u][v]['weight'] for u, v in edges]
    edge_widths = [w * 1.5 for w in weights]
else:
    edge_widths = []

# 3. 绘制节点和边 (先不画标签)
nx.draw_networkx_nodes(G, pos, node_size=node_sizes, node_color='blue', alpha=0.2)
nx.draw_networkx_edges(G, pos, width=edge_widths, edge_color='gray', alpha=0.3)

# --- 4. 绘图 (修改为 3:5 比例) ---

# 【核心修改】 设置画布大小为 3:5 比例
# 12英寸 x 20英寸 (12/20 = 0.6 = 3/5)
plt.figure(figsize=(12, 20)) 

# 1. 布局
# 注意：在窄长的画布上，k值可能需要微调。
# 如果觉得左右太挤，可以稍微减小 k；如果觉得太松，可以增大 k。
pos = nx.spring_layout(G, k=3.0, iterations=100, seed=42, scale=2)

# 2. 准备绘图参数
node_sizes = [filtered_node_weights.get(node, 1) * 120 for node in G.nodes()]

edges = G.edges()
if edges:
    weights = [G[u][v]['weight'] for u, v in edges]
    edge_widths = [w * 1.5 for w in weights]
else:
    edge_widths = []

# 3. 绘制节点和边
nx.draw_networkx_nodes(G, pos, node_size=node_sizes, node_color='blue', alpha=0.2)
nx.draw_networkx_edges(G, pos, width=edge_widths, edge_color='gray', alpha=0.3)

# 4. 准备标签文本对象
texts = []
for node, (x, y) in pos.items():
    texts.append(plt.text(x, y, node, 
                          fontsize=12, 
                          fontfamily='sans-serif',
                          color='blue', 
                          fontweight='bold',
                          ha='center', va='center'))

# 5. 调用自动避让算法 (adjustText)
print("正在优化标签位置 (3:5 布局)...")
# 在窄长的图中，文字更容易左右重叠，adjustText 会自动把它们上下错开
adjust_text(texts, 
            force_points=0.2, 
            force_text=0.5, 
            expand_points=(1.2, 1.2), 
            arrowprops=dict(arrowstyle='-', color='gray', lw=0.5))
plt.axis('off')
plt.tight_layout()

# 建议保存为图片查看，因为屏幕显示可能不全
plt.savefig('network_3_5.png', dpi=300) 
plt.show()