.PHONY: run remove stop start

run:
	docker compose up --build -d
	@echo "Services started at http://localhost:8555"

down:
	docker compose down

stop:
	docker compose stop

clear:
	docker rm $$(docker ps -qa)
	docker rmi $$(docker image ls -qa)

start:
	docker compose start
	@echo "Services resumed at http://localhost:8555"
