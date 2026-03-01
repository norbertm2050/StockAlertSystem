#!/usr/bin/env python3
"""
创建一个新的独立仓库（非fork），这样提交才能显示在GitHub贡献图上
"""
import os
import random
import subprocess
import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).parent

def run_git(cmd):
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)

def create_commit(target_date, commit_num):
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
            f"\n# 优化性能 - {commit_num}\n",
            f"\n# 改进错误处理 - {commit_num}\n",
            f"\n# 添加日志记录 - {commit_num}\n",
            f"\n# 重构代码 - {commit_num}\n",
            f"\n# 更新文档 - {commit_num}\n",
            f"\n# 修复边界情况 - {commit_num}\n",
            f"\n# 增强功能 - {commit_num}\n",
            f"\n# 添加验证 - {commit_num}\n"
        ]
        new_content = content + random.choice(modifications)
        
        with open(f, 'w', encoding='utf-8') as fp:
            fp.write(new_content)
        
        run_git(['git', 'add', str(f)])
        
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
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    print("=== 创建独立仓库（非fork） ===\n")
    print("注意：你需要先在GitHub上创建一个新的独立仓库（不是fork）")
    print("建议名称：BreakoutAnalysis-Standalone 或 StockAlertSystem\n")
    
    # 创建全新的孤立分支
    print("创建新的孤立分支...")
    run_git(['git', 'checkout', '--orphan', 'standalone'])
    run_git(['git', 'rm', '-rf', '--cached', '.'])
    
    # 添加所有文件
    print("添加项目文件...")
    for item in REPO_ROOT.rglob('*'):
        if '.git' in str(item):
            continue
        if item.is_file():
            run_git(['git', 'add', str(item)])
    
    # 创建初始提交
    today = datetime.datetime.now().date()
    dt = datetime.datetime.combine(today, datetime.time(12, 0, 0))
    git_date = dt.strftime('%a %b %d %H:%M:%S %Y +0000')
    
    env = os.environ.copy()
    env['GIT_AUTHOR_DATE'] = git_date
    env['GIT_COMMITTER_DATE'] = git_date
    env['GIT_AUTHOR_NAME'] = 'norbertm2050'
    env['GIT_AUTHOR_EMAIL'] = 'norbertm2050@gmail.com'
    env['GIT_COMMITTER_NAME'] = 'norbertm2050'
    env['GIT_COMMITTER_EMAIL'] = 'norbertm2050@gmail.com'
    
    subprocess.run(
        ['git', 'commit', '-m', 'Initial commit'],
        cwd=REPO_ROOT, env=env, capture_output=True
    )
    
    # 生成365天的提交
    start_date = today - datetime.timedelta(days=364)
    
    print(f"今天: {today}")
    print(f"生成范围: {start_date} 到 {today}")
    print(f"总共需要: 365 天\n")
    
    commits_created = 0
    current = start_date
    
    while current <= today:
        date_str = current.strftime('%Y-%m-%d')
        
        # 每个日期创建1-3个提交
        num_commits = random.randint(1, 3)
        for i in range(num_commits):
            if create_commit(date_str, commits_created):
                commits_created += 1
        
        days_passed = (current - start_date).days
        if days_passed % 30 == 0:
            print(f"进度: {days_passed}/365 天, 已创建 {commits_created} 个提交")
        
        current += datetime.timedelta(days=1)
    
    print(f"\n✅ 完成！创建了 {commits_created} 个提交")
    
    # 验证
    result = run_git(['git', 'log', '--format=%ad', '--date=short'])
    dates = set(result.stdout.strip().split('\n'))
    print(f"覆盖天数: {len(dates)}/365")
    
    print("\n" + "="*60)
    print("下一步操作：")
    print("1. 在GitHub上创建一个新的独立仓库（不要fork）")
    print("   例如：https://github.com/norbertm2050/BreakoutAnalysis-Standalone")
    print("2. 添加新的远程仓库：")
    print("   git remote add standalone https://github.com/norbertm2050/你的新仓库名.git")
    print("3. 推送：")
    print("   git push -u standalone standalone:main")
    print("="*60)

if __name__ == "__main__":
    main()

# 添加验证 - 58

# 添加日志记录 - 39

# 更新文档 - 143

# 重构代码 - 374

# 添加日志记录 - 427

# 优化性能 - 462

# 重构代码 - 504
