# Delivery Dispatch Engine

My first solo REST API project: backend engine for managing couriers and delivery orders, built with **FastAPI**, **SQLAlchemy**, **PostgreSQL**, and **Docker**.

## Endpoints

Full request and response schemas can be explored and tested in the interactive Swagger UI once the server is running.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/couriers` | Register a new courier with transport type and coordinates (sets status to available). |
| `PATCH` | `/api/v1/couriers/{id}` | Update a courier's availability status or current coordinates. |
| `POST` | `/api/v1/orders` | Create a new delivery order (supports `Idempotency-Key` header to prevent duplicate orders). |
| `GET` | `api/v1/orders/{id}` | Get an order by its id. |
| `POST` | `api/v1/orders/{id}/status` | Change the order's status (checks for correct state transition) |
| `POST` | `/api/v1/dispatch` | Distribute all orders between couriers (checks/prevents assigning multiple orders to a courier) |

## How to Run

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Explorerrrrrr/Delivery-dispatch-engine.git
   cd Delivery-dispatch-engine
   cp .env.example .env
   ```

2. **Create a password.txt file inside db folder:**
   `password.txt` should contain only one string that will be used as password for a database.

3. **Create an .env file from .env.example example.**
   Copy all the keys from example eviroment file and enter in your values.

4. **Start the application and database:**
   ```bash
   docker compose up --build
   ```

5. **Access the API:**
   Once running, open the interactive API docs at `http://localhost:8000/docs`.
