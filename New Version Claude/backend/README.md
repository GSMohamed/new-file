git clone <repo> && cd saa-mohemma
cp backend/.env.example backend/.env
# ولّد مفتاح سري وضعه في DDE_SECRET_KEY:
python -c "import secrets; print(secrets.token_hex(32))"
docker compose up --build