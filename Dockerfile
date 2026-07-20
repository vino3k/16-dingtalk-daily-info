FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p 00_new_data 01_old_data/01_first_level 01_old_data/02_second_level 01_old_data/03_third_level attachments data logs

CMD ["python", "schedule_task_simple.py"]