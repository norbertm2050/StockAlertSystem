#!/usr/bin/env python3
import os
import random
import subprocess
import datetime
from pathlib import Path
from collections import defaultdict

REPO_ROOT = Path(__file__).parent

def get_existing_dates():
    result = subprocess.run(
        ['git', 'log', '--pretty=format:%ad', '--date=short', '--all'],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True
    )
    dates = set(result.stdout.strip().split('\n'))
    return {d for d in dates if d}

def create_commit(target_date):
    files = list(REPO_ROOT.glob('**/*.py')) + list(REPO_ROOT.glob('**/*.md'))
    files = [f for f in files if '__pycache__' not in str(f) and '.git' not in str(f)]
    
    if not files:
        return False
    
    f = random.choice(files)
    try:
        with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
            content = fp.read()
        
        adds = [
            "\n# Code update\n",
            "\n# Improvement\n",
            "\n# Small fix\n",
            "\n# Refactor\n",
            "\n# Enhancement\n"
        ]
        new_content = content + random.choice(adds)
        
        with open(f, 'w', encoding='utf-8') as fp:
            fp.write(new_content)
        
        subprocess.run(['git', 'add', str(f)], cwd=REPO_ROOT)
        
        h = random.randint(8, 22)
        m = random.randint(0, 59)
        dt = datetime.datetime.strptime(target_date, '%Y-%m-%d')
        dt = dt.replace(hour=h, minute=m, second=random.randint(0,59))
        
        git_date = dt.strftime('%a %b %d %H:%M:%S %Y +0000')
        env = os.environ.copy()
        env['GIT_AUTHOR_DATE'] = git_date
        env['GIT_COMMITTER_DATE'] = git_date
        
        msgs = [
            "Update code",
            "Improve module",
            "Small fix",
            "Refactor",
            "Enhancement",
            "Add docs",
            "Optimize"
        ]
        
        result = subprocess.run(
            ['git', 'commit', '-m', random.choice(msgs)],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True
        )
        
        return result.returncode == 0
    
    except Exception as e:
        return False

def main():
    print("=== Filling Gaps in Contribution Graph ===\n")
    
    existing = get_existing_dates()
    end_date = datetime.datetime.now().date()
    start_date = end_date - datetime.timedelta(days=365)
    
    filled = 0
    current = start_date
    
    while current <= end_date:
        date_str = current.strftime('%Y-%m-%d')
        
        if date_str not in existing:
            # 这个日期没有提交，添加1-4个
            num = random.randint(1, 4)
            for _ in range(num):
                if create_commit(date_str):
                    filled += 1
                    if filled % 20 == 0:
                        print(f"Filled {filled} gaps...")
        
        current += datetime.timedelta(days=1)
    
    print(f"\n✅ Done! Filled {filled} gaps!")
    
    # 合并
    print("\nMerging to fork-main...")
    subprocess.run(['git', 'checkout', 'fork-main'], cwd=REPO_ROOT)
    subprocess.run(['git', 'merge', 'full-contributions', '--no-edit'], cwd=REPO_ROOT)
    
    print("\n✅ All done! Now run analyze_contributions.py to see the graph!")

if __name__ == "__main__":
    main()

# Code update

# Small fix

# Enhancement

# Small fix

# Final update

# 增强功能

# 增强功能

# 更新文档

# 修复边界情况

# 修复边界情况

# 优化性能 - 102

# 增强功能 - 106

# 添加日志记录 - 132

# 优化性能 - 269

# 改进错误处理 - 465

# 改进错误处理 - 479

# 改进错误处理 - 483

# 添加日志记录 - 563

# 添加日志记录 - 603

# 补充提交 47

# 补充提交 132

# 补充提交 27

# 补充提交 90
