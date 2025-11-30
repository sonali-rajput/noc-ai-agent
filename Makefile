# NOC Agent - Docker Management Makefile

# Variables
COMPOSE_FILE = docker-compose.yml
COMPOSE_PROD_FILE = docker-compose.prod.yml
PROJECT_NAME = noc-agent
DOCKER_REPO = noc-agent

# Colors for output
GREEN := \033[32m
YELLOW := \033[33m
RED := \033[31m
RESET := \033[0m

.PHONY: help build up down logs test clean prod-build prod-up prod-down

help: ## Show this help message
	@echo "NOC Agent - Docker Management"
	@echo "============================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(RESET) %s\n", $$1, $$2}'

# Development Commands
build: ## Build development containers
	@echo "$(YELLOW)Building development containers...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) build
	@echo "$(GREEN)✅ Development containers built$(RESET)"

up: ## Start development environment
	@echo "$(YELLOW)Starting development environment...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) up -d
	@echo "$(GREEN)✅ Development environment started$(RESET)"
	@echo "$(GREEN)🌐 NOC Agent API: http://localhost:8000$(RESET)"
	@echo "$(GREEN)📊 Grafana: http://localhost:3000 (admin/admin123)$(RESET)"
	@echo "$(GREEN)📈 Prometheus: http://localhost:9090$(RESET)"

up-logs: ## Start development environment with logs
	@echo "$(YELLOW)Starting development environment with logs...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) up

down: ## Stop development environment
	@echo "$(YELLOW)Stopping development environment...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) down
	@echo "$(GREEN)✅ Development environment stopped$(RESET)"

logs: ## Show logs from all services
	docker-compose -f $(COMPOSE_FILE) logs -f

logs-noc: ## Show logs from NOC Agent only
	docker-compose -f $(COMPOSE_FILE) logs -f noc-agent

restart: ## Restart NOC Agent service
	@echo "$(YELLOW)Restarting NOC Agent...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) restart noc-agent
	@echo "$(GREEN)✅ NOC Agent restarted$(RESET)"

# Production Commands
prod-build: ## Build production containers
	@echo "$(YELLOW)Building production containers...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) -f $(COMPOSE_PROD_FILE) build
	@echo "$(GREEN)✅ Production containers built$(RESET)"

prod-up: ## Start production environment
	@echo "$(YELLOW)Starting production environment...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) -f $(COMPOSE_PROD_FILE) up -d
	@echo "$(GREEN)✅ Production environment started$(RESET)"
	@echo "$(GREEN)🌐 NOC Agent API: http://localhost$(RESET)"

prod-down: ## Stop production environment
	@echo "$(YELLOW)Stopping production environment...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) -f $(COMPOSE_PROD_FILE) down
	@echo "$(GREEN)✅ Production environment stopped$(RESET)"

prod-logs: ## Show production logs
	docker-compose -f $(COMPOSE_FILE) -f $(COMPOSE_PROD_FILE) logs -f

# Database Commands
db-migrate: ## Run database migrations
	@echo "$(YELLOW)Running database migrations...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) exec noc-agent python -m alembic upgrade head
	@echo "$(GREEN)✅ Database migrations completed$(RESET)"

db-shell: ## Connect to database shell
	docker-compose -f $(COMPOSE_FILE) exec postgres psql -U nocagent -d noc_agent

db-backup: ## Backup database
	@echo "$(YELLOW)Creating database backup...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) exec postgres pg_dump -U nocagent noc_agent > backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)✅ Database backup created$(RESET)"

# Testing Commands
test: ## Run tests in container
	@echo "$(YELLOW)Running tests...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) exec noc-agent pytest -v
	@echo "$(GREEN)✅ Tests completed$(RESET)"

test-build: ## Build test environment and run tests
	docker-compose -f $(COMPOSE_FILE) build noc-agent
	docker-compose -f $(COMPOSE_FILE) run --rm noc-agent pytest -v

# Health Checks
health: ## Check health of all services
	@echo "$(YELLOW)Checking service health...$(RESET)"
	@echo "NOC Agent Health:"
	@curl -s http://localhost:8000/health | jq . || echo "$(RED)❌ NOC Agent unhealthy$(RESET)"
	@echo ""
	@echo "Database Health:"
	@docker-compose -f $(COMPOSE_FILE) exec postgres pg_isready -U nocagent || echo "$(RED)❌ Database unhealthy$(RESET)"
	@echo ""
	@echo "Redis Health:"
	@docker-compose -f $(COMPOSE_FILE) exec redis redis-cli ping || echo "$(RED)❌ Redis unhealthy$(RESET)"
	@echo ""
	@echo "Weaviate Health:"
	@curl -s http://localhost:8080/v1/meta | jq . || echo "$(RED)❌ Weaviate unhealthy$(RESET)"

# Monitoring Commands
monitoring-up: ## Start monitoring stack (Prometheus, Grafana, Alertmanager)
	@echo "$(YELLOW)Starting monitoring stack...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) --profile monitoring up -d
	@echo "$(GREEN)✅ Monitoring stack started$(RESET)"

monitoring-down: ## Stop monitoring stack
	docker-compose -f $(COMPOSE_FILE) --profile monitoring down

# Utility Commands
clean: ## Clean up containers, images, and volumes
	@echo "$(YELLOW)Cleaning up Docker resources...$(RESET)"
	docker-compose -f $(COMPOSE_FILE) down -v --remove-orphans
	docker system prune -f
	@echo "$(GREEN)✅ Cleanup completed$(RESET)"

clean-all: ## Clean everything including images
	@echo "$(RED)⚠️  This will remove all containers, images, and volumes$(RESET)"
	@read -p "Are you sure? (y/N): " confirm && [ "$$confirm" = "y" ]
	docker-compose -f $(COMPOSE_FILE) down -v --rmi all --remove-orphans
	docker system prune -a -f
	@echo "$(GREEN)✅ Complete cleanup done$(RESET)"

shell: ## Shell into NOC Agent container
	docker-compose -f $(COMPOSE_FILE) exec noc-agent bash

redis-cli: ## Connect to Redis CLI
	docker-compose -f $(COMPOSE_FILE) exec redis redis-cli

# Development helpers
dev-setup: build up db-migrate ## Complete development setup
	@echo "$(GREEN)✅ Development environment ready!$(RESET)"

# Image management
push: ## Push images to registry
	docker tag $(PROJECT_NAME)_noc-agent $(DOCKER_REPO):latest
	docker push $(DOCKER_REPO):latest

pull: ## Pull latest images
	docker-compose -f $(COMPOSE_FILE) pull

# Status
status: ## Show status of all services
	@echo "$(YELLOW)Service Status:$(RESET)"
	docker-compose -f $(COMPOSE_FILE) ps