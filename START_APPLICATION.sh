#!/bin/bash

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}       DiabetesAI Prediction System - Startup${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"

# Kill any existing processes
pkill -f "next dev" 2>/dev/null
pkill -f "uvicorn" 2>/dev/null
sleep 1

# Start backend
echo -e "\n${YELLOW}Starting Backend Server...${NC}"
cd "$(dirname "$0")/backend"
python -m uvicorn main:app --host 0.0.0.0 --port 8002 > ../backend.log 2>&1 &
BACKEND_PID=$!
sleep 3

# Verify backend
if curl -s http://localhost:8002/docs &>/dev/null; then
    echo -e "${GREEN}✓ Backend running on port 8002${NC}"
else
    echo -e "${YELLOW}⚠ Backend starting, may take a moment...${NC}"
fi

# Start frontend
echo -e "\n${YELLOW}Starting Frontend Server...${NC}"
cd /Users/chhayanhazarika/Desktop/diabetes-prediction/frontend
npm run dev > ../frontend.log 2>&1 &
FRONTEND_PID=$!
sleep 6

# Verify frontend
if curl -s http://localhost:3000/login | grep -q "Sign in"; then
    echo -e "${GREEN}✓ Frontend running on port 3000${NC}"
else
    echo -e "${YELLOW}⚠ Frontend starting, may take a moment...${NC}"
fi

echo -e "\n${BLUE}═══════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}APPLICATION READY!${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${YELLOW}📍 Access Points:${NC}"
echo -e "   Frontend:    ${GREEN}http://localhost:3000${NC}"
echo -e "   Backend API: ${GREEN}http://localhost:8002${NC}"
echo -e "   API Docs:    ${GREEN}http://localhost:8002/docs${NC}"
echo ""
echo -e "${YELLOW}🔗 Quick Links:${NC}"
echo -e "   Login:      ${GREEN}http://localhost:3000/login${NC}"
echo -e "   Register:   ${GREEN}http://localhost:3000/register${NC}"
echo -e "   Dashboard:  ${GREEN}http://localhost:3000/dashboard${NC}"
echo -e "   Predictions:${GREEN}http://localhost:3000/predict${NC}"
echo -e "   History:    ${GREEN}http://localhost:3000/history${NC}"
echo -e "   Analytics:  ${GREEN}http://localhost:3000/analytics${NC}"
echo ""
echo -e "${YELLOW}💡 Demo Credentials:${NC}"
echo -e "   Any email and password can be used to register"
echo ""
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo -e "Press Ctrl+C to stop all services"
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo ""

# Wait for both processes
wait
