import re

def clean_markdown(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. 替换名称
    content = content.replace("Info-Swift 基于AI的", "基于AI的")
    content = content.replace("Info-Swift", "")
    content = content.replace("基于AI的个性化新闻聚合与摘要系统的设计与实现", "基于AI的个性化新闻聚合与摘要系统的开发")

    # 2. 找到“摘要：随”或者 “摘要：” 来判断切割点
    # 在这个点之前的所有东西全部砍掉（删除原来的封面、原创声明等）
    
    idx = content.find("摘要：")
    if idx != -1:
        # Cut everything before 摘要：
        content = content[idx:]

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
        
    print("Markdown cleaned perfectly!")

if __name__ == "__main__":
    clean_markdown(r"e:\桌面图标\hy\docs\thesis\thesis_complete.md")
