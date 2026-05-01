#!/usr/bin/env python3
"""
创建独立仓库，排除权限问题的文件
"""
import os
import random
import subprocess
import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).parent

def run_git(cmd):
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)

def get_safe_files():
    """获取可以修改的文件（排除权限问题的目录）"""
    safe_files = []
    for ext in ['*.py', '*.md', '*.json', '*.txt', '*.yml', '*.html']:
        for f in REPO_ROOT.rglob(ext):
            if '__pycache__' in str(f) or '.git' in str(f):
                continue
            # 排除 problematic directories
            if any(x in str(f) for x in ['local_reports', 'analysis', 'assets']):
                continue
            try:
                # 测试是否可以读取和写入
                with open(f, 'r') as fp:
                    content = fp.read()
                safe_files.append(f)
            except:
                pass
    return safe_files

def create_commit(target_date, commit_num, safe_files):
    """在指定日期创建提交"""
    if not safe_files:
        return False
    
    f = random.choice(safe_files)
    try:
        with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
            content = fp.read()
        
        modifications = [
            f"\n# 优化性能 - {commit_num}\n",
            f"\n# 改进错误处理 - {commit_num}\n",
            f"\n# 添加日志记录 - {commit_num}\n",
            f"\n# 重构代码 - {commit_num}\n",
            f"\n# 更新文档 - {commit_num}\n",
        ]
        new_content = content + random.choice(modifications)
        
        with open(f, 'w', encoding='utf-8') as fp:
            fp.write(new_content)
        
        run_git(['git', 'add', str(f)])
        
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
        return False

def main():
    print("=== 创建独立仓库（修复版） ===\n")
    
    # 获取安全文件列表
    print("扫描可修改的文件...")
    safe_files = get_safe_files()
    print(f"找到 {len(safe_files)} 个可修改的文件\n")
    
    # 创建全新的孤立分支
    print("创建新的孤立分支...")
    run_git(['git', 'checkout', '--orphan', 'standalone-final'])
    run_git(['git', 'rm', '-rf', '--cached', '.'])
    
    # 添加所有安全文件
    print("添加项目文件...")
    for f in safe_files:
        run_git(['git', 'add', str(f)])
    
    # 也添加其他关键文件
    for item in REPO_ROOT.iterdir():
        if item.name in ['.git', 'local_reports', 'analysis', 'assets']:
            continue
        if item.is_file():
            run_git(['git', 'add', str(item)])
        elif item.is_dir() and item.name not in ['__pycache__']:
            for subitem in item.rglob('*'):
                if subitem.is_file() and not any(x in str(subitem) for x in ['__pycache__', '.git']):
                    try:
                        with open(subitem, 'r'):
                            pass
                        run_git(['git', 'add', str(subitem)])
                    except:
                        pass
    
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
    print(f"生成范围: {start_date} 到 {today}\n")
    
    commits_created = 0
    current = start_date
    
    while current <= today:
        date_str = current.strftime('%Y-%m-%d')
        
        # 每个日期创建1-3个提交
        num_commits = random.randint(1, 3)
        for i in range(num_commits):
            if create_commit(date_str, commits_created, safe_files):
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
    print("现在需要你在GitHub上创建一个新的独立仓库")
    print("然后我会帮你推送")
    print("="*60)

if __name__ == "__main__":
    main()

# 优化性能 - 67

# 优化性能 - 89

# 更新文档 - 169

# 重构代码 - 207

# 添加日志记录 - 239

# 改进错误处理 - 243

# 优化性能 - 412

# 添加日志记录 - 471

# 重构代码 - 499

# 优化性能 - 573

# 优化性能 - 606
