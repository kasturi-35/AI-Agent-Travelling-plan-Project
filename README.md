# Roamwise — Intelligent Multi-Agent Travel Planner

A responsive Flask web app that simulates five collaborating travel-planning agents. The destination, budget, hotel, itinerary, and coordinator agents combine a traveller's preferences into a day-by-day plan and transparent cost estimate in Indian rupees.

## Run locally

1. Install Python 3.9 or newer.
2. From this project directory, create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies and launch the app:

   ```powershell
   pip install -r requirements.txt
   python app.py
   ```

4. Open <http://127.0.0.1:5000>.

## Deploy on Render

1. Push this project to GitHub.
2. In Render, choose **New +** → **Blueprint** and connect the GitHub repository.
3. Render reads `render.yaml` to install dependencies and start the Flask app with Gunicorn. Confirm the settings and create the service.
4. When the deployment finishes, open the `.onrender.com` URL shown in the Render dashboard.

The free web service may spin down after inactivity, so its first request after a pause can take longer. No environment variables or external services are required.

## How it works

- The browser validates the form and submits trip details to `POST /api/plan`.
- The Flask backend validates them again and runs the modular agent simulations in `app.py`.
- The planner returns destination ideas, estimated transportation/accommodation/food/sightseeing costs, sample hotel tiers, an itinerary, and travel tips.
- **Regenerate itinerary** reruns the plan with the current form details. **Download PDF** opens the browser's print dialog; choose “Save as PDF”.

## Important estimate notes

This project uses illustrative, hard-coded sample data. It does not use an LLM or external travel APIs, and it does not check live fares, hotel prices, ratings, availability, entry fees, or bookings. Hotel names and ratings are fictional examples, not endorsements or verified properties. Estimates are intended for early planning only; confirm current details with providers before making reservations. For destinations outside the included sample list, the planner keeps the traveller's choice and uses general local-exploration itinerary prompts.
