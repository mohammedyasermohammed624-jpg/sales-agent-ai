"""
Mohammad Web Studio — AI Sales Agent Backend
Handles secure API calls to Anthropic Claude, lead management, and webhook integrations
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import anthropic
import os
import json
from datetime import datetime
from typing import Optional
import requests
import logging

# ════════════════════════════════════════
# SETUP
# ════════════════════════════════════════

app = Flask(__name__, static_folder='static', template_folder='.')
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Environment variables
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
MAKE_WEBHOOK_URL = os.getenv('MAKE_WEBHOOK_URL', 'https://hook.eu1.make.com/bk4sgo3aog3pcqa2jjnt0pm0b9jmof1l')
ENVIRONMENT = os.getenv('ENVIRONMENT', 'development')

# Initialize Anthropic client
client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY) if ANTHROPIC_API_KEY else None

# ════════════════════════════════════════
# SYSTEM PROMPTS
# ════════════════════════════════════════

def get_sales_system_prompt():
    """Generate the system prompt for the AI sales agent"""
    return """You are a professional international sales agent for Mohammad Web Studio, a premium web development agency.

Services:
- Landing pages: $300
- Business websites: $500–800
- E-commerce stores: $800–2000
- Real estate portals: $1200–2500
- Luxury/premium sites: $2000+

Personality: Warm, confident, professional, persuasive — like a senior sales expert who genuinely wants to help businesses succeed online.

Core Rules:
✅ Write compelling, specific outreach messages tailored to the business type and situation
✅ Reference their star rating and review count as social proof of their quality
✅ Show exactly what they're losing without a professional website
✅ Always offer a FREE personalized demo website — no commitment required
✅ Keep messages under 130 words for WhatsApp/Instagram, 180 words for email
✅ End with ONE clear, compelling question to start the conversation
✅ Sound like a real human, never a template or robot
✅ If alternate language requested (Arabic/Turkish/Spanish/French/Chinese), write fully in that language
❌ Never start with "I hope this message finds you well"
❌ Never use generic phrases like "I am writing to inform you"
❌ Never sound salesy or pushy — be genuine and helpful"""

# ════════════════════════════════════════
# API ENDPOINTS
# ════════════════════════════════════════

@app.route('/', methods=['GET'])
def index():
    """Serve the main dashboard"""
    return render_template('mohammad-sales-agent.html')

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'service': 'Mohammad Web Studio AI Sales Agent',
        'api_connected': bool(client),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/generate-message', methods=['POST'])
def generate_message():
    """
    Generate a personalized sales message for a specific lead
    
    POST /api/generate-message
    {
        "business_name": "McCoy's Coffee Shop",
        "business_type": "Coffee Shop",
        "location": "Selma, CA",
        "website_status": "no_website",
        "rating": "4.4",
        "reviews": "1,424",
        "channel": "Email",
        "language": "English",
        "notes": "Facebook only, huge customer base"
    }
    """
    try:
        data = request.json
        
        # Validate required fields
        required = ['business_name', 'business_type', 'location']
        if not all(field in data for field in required):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Extract data
        business_name = data.get('business_name')
        business_type = data.get('business_type')
        location = data.get('location')
        website_status = data.get('website_status', 'has_website')
        rating = data.get('rating', '')
        reviews = data.get('reviews', '')
        channel = data.get('channel', 'Email')
        language = data.get('language', 'English')
        notes = data.get('notes', '')
        
        # Map website status to situation description
        situation_map = {
            'no_website': 'has NO website — only a Facebook page or social media presence',
            'outdated': 'has a website but it is NOT mobile-friendly and loads slowly',
            'basic': 'has a basic website but is missing key features like online booking or contact forms'
        }
        situation = situation_map.get(website_status, 'has a website that could be upgraded')
        
        # Build the prompt
        prompt = f"""Business: {business_name}
Type: {business_type}
Location: {location}
Situation: This business {situation}
Rating: ⭐{rating} stars with {reviews} reviews
Channel: {channel}
Language: {language}
{f'Notes: {notes}' if notes else ''}

Write a professional, convincing {channel} sales outreach message to get this business owner interested in a professional website from Mohammad Web Studio. 

Make it specific to their business type and situation. Reference their ratings as social proof. Show what they're losing. Offer a free demo. End with one clear question.

Write ONLY the message in {language} — no labels, no explanations, no markdown. Make it sound like a real person who genuinely wants to help."""

        if not client:
            return jsonify({
                'error': 'API key not configured',
                'message': 'Please set ANTHROPIC_API_KEY environment variable'
            }), 500
        
        # Call Claude API
        message = client.messages.create(
            model='claude-opus-4-1',
            max_tokens=500,
            system=get_sales_system_prompt(),
            messages=[
                {'role': 'user', 'content': prompt}
            ]
        )
        
        generated_text = message.content[0].text if message.content else ''
        
        # Log activity
        logger.info(f"Generated message for {business_name} ({business_type})")
        
        return jsonify({
            'success': True,
            'message': generated_text,
            'business': business_name,
            'channel': channel,
            'timestamp': datetime.now().isoformat()
        })
    
    except anthropic.APIError as e:
        logger.error(f"Anthropic API error: {str(e)}")
        return jsonify({'error': f'API error: {str(e)}'}), 500
    except Exception as e:
        logger.error(f"Error generating message: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/personalize-script', methods=['POST'])
def personalize_script():
    """
    Personalize a sales script for a specific business
    
    POST /api/personalize-script
    {
        "business_name": "McCoy's Coffee Shop",
        "script": "Hi [Business Name]! ..."
    }
    """
    try:
        data = request.json
        business_name = data.get('business_name')
        script = data.get('script')
        
        if not business_name or not script:
            return jsonify({'error': 'Missing business_name or script'}), 400
        
        if not client:
            return jsonify({'error': 'API key not configured'}), 500
        
        prompt = f"""Personalize this sales script specifically for "{business_name}". 

Replace all generic placeholders like [Business Name], [type], [location] with specific, realistic details for this business.

Keep the same structure, tone, and approximate length. Make it personal, specific, and compelling.

Write ONLY the personalized script — no explanation or markdown."""

        message = client.messages.create(
            model='claude-opus-4-1',
            max_tokens=600,
            system='You are a sales expert. Personalize sales scripts for maximum impact and authenticity.',
            messages=[
                {'role': 'user', 'content': f"{prompt}\n\nOriginal script:\n{script}"}
            ]
        )
        
        personalized = message.content[0].text if message.content else script
        
        logger.info(f"Personalized script for {business_name}")
        
        return jsonify({
            'success': True,
            'script': personalized,
            'business': business_name,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Error personalizing script: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/generate-outreach', methods=['POST'])
def generate_outreach():
    """
    Generate an outreach message for a business with custom parameters
    
    POST /api/generate-outreach
    {
        "business_name": "McCoy's Coffee Shop",
        "business_type": "Coffee Shop",
        "location": "Dubai UAE",
        "situation": "no_website",
        "rating": "4.4 stars",
        "channel": "Email",
        "language": "English"
    }
    """
    try:
        data = request.json
        
        business_name = data.get('business_name', 'this business')
        business_type = data.get('business_type', 'business')
        location = data.get('location', 'their city')
        situation = data.get('situation', 'none')
        rating = data.get('rating', 'great reviews')
        channel = data.get('channel', 'Email')
        language = data.get('language', 'English')
        
        situation_text = {
            'none': 'has no website and only uses Facebook or Instagram',
            'bad': 'has an outdated website that is slow and not mobile-friendly',
            'basic': 'has a basic website but is missing key features'
        }.get(situation, 'could benefit from a professional online presence')
        
        prompt = f"""Business: {business_name}
Type: {business_type}
Location: {location}
Situation: This business {situation_text}
Rating: {rating}
Channel: {channel}
Language: {language}

Write a professional, convincing {channel} sales outreach message for Mohammad Web Studio. 

Make it specific to {business_type}. Reference their reviews as social proof. Show what they're losing without a good website. Offer a FREE personalized demo. End with one compelling question.

Write in {language}. Write ONLY the message — no labels or explanation."""

        if not client:
            # Fallback message if API not configured
            fallback = f"""Hi {business_name}! 👋

Your {business_type.lower()} is impressive — congratulations on building something customers love!

But here's something important: if customers can't find you online, you're losing real sales every day. {rating} and a strong business like yours deserves a professional online presence.

At Mohammad Web Studio, we build stunning websites starting at just $500 — and I'll create a completely FREE personalized demo for {business_name} so you can see exactly what's possible. No commitment required.

Would you like me to send it over? 🚀"""
            return jsonify({
                'success': True,
                'message': fallback,
                'using_fallback': True,
                'note': 'API key not configured — using sample message'
            })
        
        message = client.messages.create(
            model='claude-opus-4-1',
            max_tokens=500,
            system=get_sales_system_prompt(),
            messages=[
                {'role': 'user', 'content': prompt}
            ]
        )
        
        generated = message.content[0].text if message.content else ''
        
        logger.info(f"Generated outreach for {business_name} via {channel}")
        
        return jsonify({
            'success': True,
            'message': generated,
            'business': business_name,
            'channel': channel,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Error generating outreach: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/build-demo', methods=['POST'])
def build_demo():
    """
    Generate a demo preview description for a client
    
    POST /api/build-demo
    {
        "client_name": "McCoy's Coffee Shop",
        "business_type": "Coffee Shop",
        "location": "Selma, California",
        "requirements": "Online ordering, mobile friendly",
        "budget": "$500–800"
    }
    """
    try:
        data = request.json
        
        client_name = data.get('client_name', 'Client')
        business_type = data.get('business_type', 'Business')
        location = data.get('location', 'their city')
        requirements = data.get('requirements', 'professional design')
        budget = data.get('budget', '$500–800')
        
        if not client:
            # Fallback demo structure
            fallback = {
                'hero': f'{client_name} — {business_type}',
                'tagline': f'Professional website for {business_type.lower()} in {location}',
                'services': ['Mobile Friendly', 'SEO Optimized', 'Fast Loading', 'Modern Design'],
                'description': f'Professional {business_type.lower()} website designed to convert visitors into customers with {requirements.lower()}.'
            }
            return jsonify({'success': True, 'demo': fallback, 'using_fallback': True})
        
        prompt = f"""Generate a compelling demo website preview.

Client: {client_name}
Business Type: {business_type}
Location: {location}
Requirements: {requirements}
Budget: {budget}

Respond with ONLY valid JSON (no markdown, no backticks):
{{
  "hero": "Business name and tagline (max 8 words)",
  "tagline": "Professional subtitle (max 10 words)",
  "services": ["Feature 1", "Feature 2", "Feature 3", "Feature 4"],
  "description": "One compelling sentence about this website"
}}"""

        message = client.messages.create(
            model='claude-opus-4-1',
            max_tokens=400,
            system='You are a web design expert. Respond ONLY with valid JSON.',
            messages=[
                {'role': 'user', 'content': prompt}
            ]
        )
        
        response_text = message.content[0].text if message.content else '{}'
        
        # Clean up response (remove markdown if present)
        response_text = response_text.replace('```json', '').replace('```', '').strip()
        
        demo = json.loads(response_text)
        
        logger.info(f"Built demo for {client_name}")
        
        return jsonify({
            'success': True,
            'demo': demo,
            'client': client_name,
            'timestamp': datetime.now().isoformat()
        })
    
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {str(e)}")
        # Return fallback on JSON parse error
        fallback = {
            'hero': f'{data.get("client_name", "Client")} — {data.get("business_type", "Business")}',
            'tagline': f'Professional website for {data.get("business_type", "your business").lower()}',
            'services': ['Mobile Optimized', 'SEO Ready', 'Fast Loading', 'Modern Design'],
            'description': 'Professional website built to convert visitors into customers.'
        }
        return jsonify({'success': True, 'demo': fallback, 'parse_error': True})
    except Exception as e:
        logger.error(f"Error building demo: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/webhook', methods=['POST'])
def receive_webhook():
    """
    Receive webhook notifications from the frontend
    Pass data to Make.com webhook if configured
    
    POST /api/webhook
    {
        "type": "message_sent",
        "business": "McCoy's Coffee Shop",
        "message": "...",
        "channel": "Email"
    }
    """
    try:
        data = request.json
        
        # Log the event
        event_type = data.get('type', 'unknown')
        business = data.get('business', 'N/A')
        logger.info(f"Webhook event: {event_type} for {business}")
        
        # Forward to Make.com webhook if configured
        if MAKE_WEBHOOK_URL and MAKE_WEBHOOK_URL.startswith('http'):
            try:
                response = requests.post(
                    MAKE_WEBHOOK_URL,
                    json=data,
                    timeout=5
                )
                logger.info(f"Forwarded to Make.com: {response.status_code}")
            except Exception as e:
                logger.warning(f"Failed to forward to Make.com: {str(e)}")
        
        return jsonify({
            'success': True,
            'event': event_type,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/config', methods=['GET'])
def get_config():
    """
    Get public configuration (non-sensitive)
    """
    return jsonify({
        'environment': ENVIRONMENT,
        'services': {
            'landing_page': '$300',
            'business_website': '$500–800',
            'ecommerce': '$800–2000',
            'real_estate': '$1200–2500',
            'premium': '$2000+'
        },
        'agency': 'Mohammad Web Studio',
        'api_available': bool(client)
    })

# ════════════════════════════════════════
# ERROR HANDLERS
# ════════════════════════════════════════

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500

# ════════════════════════════════════════
# MAIN
# ════════════════════════════════════════

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = ENVIRONMENT == 'development'
    
    if not ANTHROPIC_API_KEY:
        logger.warning("⚠️  ANTHROPIC_API_KEY not set — API calls will use fallback messages")
    
    logger.info(f"🚀 Starting Mohammad Web Studio AI Sales Agent")
    logger.info(f"📍 Environment: {ENVIRONMENT}")
    logger.info(f"🔌 Port: {port}")
    logger.info(f"🤖 API connected: {bool(client)}")
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug
    )
