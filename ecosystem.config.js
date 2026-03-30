module.exports = {
  apps: [
    {
      name: 'dingtalk-daily',
      script: 'schedule_task_simple.py',
      interpreter: './venv/bin/python', // 指定虚拟环境中的Python解释器
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      log_file: 'pm2-logs.log',
      out_file: 'pm2-out.log',
      error_file: 'pm2-error.log',
      env: {
        NODE_ENV: 'production'
      }
    }
  ]
};