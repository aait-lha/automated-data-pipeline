# Choose an appropriate base image
FROM python:3.12-slim

# Set environment variables
# ENV PYTHONUNBUFFERED=1

# Set the working directory
WORKDIR /app

# Install dependencies before copying source for cache optimization
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Expose Streamlit's default port
EXPOSE 8501

# Command to run the application
CMD ["streamlit", "run", "interface.py", "--server.port=8501", "--server.address=0.0.0.0"]
