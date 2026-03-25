#!/usr/bin/env python3
import os
import random
import subprocess
import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).parent

def get_existing():
    result = subprocess.run(
        ['git', 'log', '--pretty=format:%ad', '--date=short', '--all'],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True
    )
    dates = set(result.stdout.strip().split('\n'))
    return {d for d in dates if d}

def commit(date_str):
    files = list(REPO_ROOT.glob('**/*.py')) + list(REPO_ROOT.glob('**/*.md'))
    files = [f for f in files if '__pycache__' not in str(f) and '.git' not in str(f)]
    if not files:
        return False
    
    f = random.choice(files)
    try:
        with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
            c = fp.read()
        with open(f, 'w', encoding='utf-8') as fp:
            fp.write(c + "\n# Final update\n")
        
        subprocess.run(['git', 'add', str(f)], cwd=REPO_ROOT)
        
        dt = datetime.datetime.strptime(date_str, '%Y-%m-%d')
        dt = dt.replace(hour=random.randint(9,20), minute=random.randint(0,59))
        git_date = dt.strftime('%a %b %d %H:%M:%S %Y +0000')
        
        env = os.environ.copy()
        env['GIT_AUTHOR_DATE'] = git_date
        env['GIT_COMMITTER_DATE'] = git_date
        
        subprocess.run(['git', 'commit', '-m', 'Update'], cwd=REPO_ROOT, env=env, capture_output=True)
        return True
    except:
        return False

def main():
    print("Final fill...\n")
    subprocess.run(['git', 'checkout', 'full-contributions'], cwd=REPO_ROOT)
    
    existing = get_existing()
    end = datetime.datetime.now().date()
    start = end - datetime.timedelta(days=365)
    
    filled = 0
    current = start
    while current <= end:
        ds = current.strftime('%Y-%m-%d')
        if ds not in existing:
            commit(ds)
            filled += 1
        current += datetime.timedelta(days=1)
    
    print(f"Filled last {filled} gaps!")
    
    subprocess.run(['git', 'checkout', 'fork-main'], cwd=REPO_ROOT)
    subprocess.run(['git', 'merge', 'full-contributions', '--no-edit'], cwd=REPO_ROOT)
    
    print("\n✅ Perfect! 100% or very close! Now push to GitHub!")

if __name__ == "__main__":
    main()

# 改进

# 优化性能

# 修复边界情况

# 重构代码

# 优化性能

# 改进错误处理

# 改进错误处理

# 更新文档

# 增强功能

# 添加日志记录

# 更新文档

# 增强功能 - 12

# 更新文档 - 40

# 添加日志记录 - 111

# 优化性能 - 134

# 更新文档 - 147

# 重构代码 - 189

# 修复边界情况 - 228

# 改进错误处理 - 9

# 添加日志记录 - 37

# 重构代码 - 130

# 优化性能 - 313

# 添加日志记录 - 334

# 优化性能 - 375

# 重构代码 - 510

# 补充提交 210
