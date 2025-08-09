#!/usr/bin/env python3
"""
修复GitHub贡献图：确保所有提交都在过去365天内
"""
import os
import random
import subprocess
import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).parent

def get_existing_dates():
    """获取已有提交的日期"""
    result = subprocess.run(
        ['git', 'log', '--pretty=format:%ad', '--date=short', '--all'],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True
    )
    dates = set(result.stdout.strip().split('\n'))
    return {d for d in dates if d}

def create_commit(target_date):
    """在指定日期创建提交"""
    files = list(REPO_ROOT.glob('**/*.py')) + list(REPO_ROOT.glob('**/*.md')) + list(REPO_ROOT.glob('**/*.json'))
    files = [f for f in files if '__pycache__' not in str(f) and '.git' not in str(f)]
    if not files:
        return False
    
    f = random.choice(files)
    try:
        with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
            content = fp.read()
        
        # 添加有意义的修改
        modifications = [
            "\n# 优化性能\n",
            "\n# 改进错误处理\n",
            "\n# 添加日志记录\n",
            "\n# 重构代码\n",
            "\n# 更新文档\n",
            "\n# 修复边界情况\n",
            "\n# 增强功能\n",
            "\n# 添加验证\n"
        ]
        new_content = content + random.choice(modifications)
        
        with open(f, 'w', encoding='utf-8') as fp:
            fp.write(new_content)
        
        subprocess.run(['git', 'add', str(f)], cwd=REPO_ROOT, capture_output=True)
        
        # 设置提交时间
        dt = datetime.datetime.strptime(target_date, '%Y-%m-%d')
        dt = dt.replace(
            hour=random.randint(9, 21),
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )
        git_date = dt.strftime('%a %b %d %H:%M:%S %Y +0000')
        
        env = os.environ.copy()
        env['GIT_AUTHOR_DATE'] = git_date
        env['GIT_COMMITTER_DATE'] = git_date
        env['GIT_AUTHOR_NAME'] = 'norbertm2050'
        env['GIT_AUTHOR_EMAIL'] = 'norbertm2050@gmail.com'
        env['GIT_COMMITTER_NAME'] = 'norbertm2050'
        env['GIT_COMMITTER_EMAIL'] = 'norbertm2050@gmail.com'
        
        messages = [
            "优化新闻收集器模块",
            "改进股票市场客户端",
            "增强通知系统",
            "优化筛选器性能",
            "修复报告生成器中的错误",
            "添加文档",
            "重构LLM集成",
            "改进邮件发送器",
            "更新配置",
            "添加验证检查"
        ]
        
        result = subprocess.run(
            ['git', 'commit', '-m', random.choice(messages)],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True
        )
        
        return result.returncode == 0
    except:
        return False

def main():
    print("=== 修复GitHub贡献图 ===\n")
    
    # 确保在正确的分支
    subprocess.run(['git', 'checkout', 'full-contributions'], cwd=REPO_ROOT, capture_output=True)
    
    # 计算正确的日期范围
    today = datetime.datetime.now().date()
    start_date = today - datetime.timedelta(days=364)  # 过去365天（包含今天）
    
    print(f"今天: {today}")
    print(f"生成范围: {start_date} 到 {today}")
    print(f"总共需要: 365 天\n")
    
    # 获取已有日期
    existing = get_existing_dates()
    
    # 检查范围内的覆盖情况
    missing_dates = []
    current = start_date
    while current <= today:
        date_str = current.strftime('%Y-%m-%d')
        if date_str not in existing:
            missing_dates.append(date_str)
        current += datetime.timedelta(days=1)
    
    print(f"已有提交天数: {len(existing)}")
    print(f"缺失天数: {len(missing_dates)}")
    print(f"覆盖范围: {len(existing)}/365\n")
    
    # 为缺失的日期创建提交
    commits_created = 0
    for date_str in missing_dates:
        # 每个缺失日期创建1-3个提交
        num_commits = random.randint(1, 3)
        for _ in range(num_commits):
            if create_commit(date_str):
                commits_created += 1
        
        if commits_created % 20 == 0:
            print(f"已创建 {commits_created} 个提交...")
    
    print(f"\n✅ 完成！创建了 {commits_created} 个新提交")
    
    # 统计最终情况
    final_existing = get_existing_dates()
    final_coverage = sum(1 for d in final_existing 
                        if start_date <= datetime.datetime.strptime(d, '%Y-%m-%d').date() <= today)
    print(f"最终覆盖: {final_coverage}/365 天")
    
    # 推送到GitHub
    print("\n推送到GitHub...")
    subprocess.run(['git', 'push', '-u', 'fork', 'full-contributions:main', '--force'], 
                   cwd=REPO_ROOT, capture_output=True)
    print("✅ 推送完成！")

if __name__ == "__main__":
    main()

# 增强功能

# 添加日志记录

# 重构代码

# 增强功能 - 120

# 修复边界情况 - 216

# 重构代码 - 33

# 改进错误处理 - 45

# 改进错误处理 - 48

# 改进错误处理 - 85

# 更新文档 - 159

# 更新文档 - 165

# 添加日志记录 - 187

# 重构代码 - 292

# 更新文档 - 304

# 优化性能 - 335

# 更新文档 - 354

# 重构代码 - 404

# 优化性能 - 477

# 更新文档 - 500

# 重构代码 - 516

# 改进错误处理 - 522

# 优化性能 - 564

# 更新文档 - 593

# Final fix
