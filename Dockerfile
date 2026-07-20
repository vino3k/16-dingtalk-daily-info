FROM python:3.11-slim

# 设置时区为东八区
ENV TZ=Asia/Shanghai
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p 00_new_data 01_old_data/01_first_level 01_old_data/02_second_level 01_old_data/03_third_level attachments data logs

CMD ["python", "schedule_task_simple.py"]