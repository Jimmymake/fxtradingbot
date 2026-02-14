"""
AI Demo mode for the trading bot
"""

import asyncio
import random
from datetime import datetime
from typing import List

from strategy import TradeSignal


async def run_ai_demo_mode():
    """Run AI demo mode showing various AI integration concepts"""
    print("\n" + "="*60)
    print("AI TRADING BOT DEMO")
    print("="*60)
    
    # Demo 1: Simple AI Prediction
    await demo_simple_ai_prediction()
    
    # Demo 2: Hybrid AI + Moving Average Strategy
    await demo_hybrid_strategy()
    
    # Demo 3: Ensemble AI Models
    await demo_ensemble_models()
    
    # Demo 4: AI Feature Extraction
    await demo_ai_feature_extraction()
    
    print("\n" + "="*60)
    print("AI DEMO COMPLETED")
    print("="*60)


async def demo_simple_ai_prediction():
    """Demo simple AI prediction"""
    print("\n🤖 Demo 1: Simple AI Prediction")
    print("-" * 40)
    
    symbols = ["EURUSD", "GBPUSD", "USDJPY"]
    
    for symbol in symbols:
        # Simulate AI prediction
        ai_prediction = await simulate_ai_prediction(symbol)
        
        print(f"Symbol: {symbol}")
        print(f"  AI Prediction: {ai_prediction['direction']}")
        print(f"  Confidence: {ai_prediction['confidence']:.2f}")
        print(f"  Reasoning: {ai_prediction['reasoning']}")
        print(f"  Price Target: {ai_prediction['price_target']:.5f}")
        print()


async def demo_hybrid_strategy():
    """Demo hybrid AI + Moving Average strategy"""
    print("\n🔄 Demo 2: Hybrid AI + Moving Average Strategy")
    print("-" * 50)
    
    symbol = "EURUSD"
    current_price = 1.1050
    
    # Get AI prediction
    ai_prediction = await simulate_ai_prediction(symbol)
    
    # Get Moving Average signal (simulated)
    ma_signal = simulate_ma_signal(symbol, current_price)
    
    # Combine signals
    hybrid_signal = combine_signals(ai_prediction, ma_signal, current_price)
    
    print(f"Symbol: {symbol}")
    print(f"Current Price: {current_price:.5f}")
    print(f"AI Prediction: {ai_prediction['direction']} (Confidence: {ai_prediction['confidence']:.2f})")
    print(f"MA Signal: {ma_signal['type']} (Confidence: {ma_signal['confidence']:.2f})")
    print(f"Hybrid Signal: {hybrid_signal['type']} (Confidence: {hybrid_signal['confidence']:.2f})")
    print(f"Final Decision: {hybrid_signal['decision']}")
    print()


async def demo_ensemble_models():
    """Demo ensemble AI models"""
    print("\n🎯 Demo 3: Ensemble AI Models")
    print("-" * 35)
    
    symbol = "EURUSD"
    
    # Simulate multiple AI models
    models = [
        {"name": "LSTM Neural Network", "weight": 0.3},
        {"name": "Random Forest", "weight": 0.25},
        {"name": "Support Vector Machine", "weight": 0.2},
        {"name": "Gradient Boosting", "weight": 0.15},
        {"name": "Linear Regression", "weight": 0.1}
    ]
    
    predictions = []
    for model in models:
        prediction = await simulate_ai_prediction(symbol)
        prediction["model"] = model["name"]
        prediction["weight"] = model["weight"]
        predictions.append(prediction)
    
    # Calculate ensemble prediction
    ensemble_result = calculate_ensemble_prediction(predictions)
    
    print(f"Symbol: {symbol}")
    print("Individual Model Predictions:")
    for pred in predictions:
        print(f"  {pred['model']}: {pred['direction']} "
              f"(Confidence: {pred['confidence']:.2f}, Weight: {pred['weight']:.2f})")
    
    print(f"\nEnsemble Result:")
    print(f"  Direction: {ensemble_result['direction']}")
    print(f"  Confidence: {ensemble_result['confidence']:.2f}")
    print(f"  Agreement: {ensemble_result['agreement']:.1f}%")
    print()


async def demo_ai_feature_extraction():
    """Demo AI feature extraction"""
    print("\n🔍 Demo 4: AI Feature Extraction")
    print("-" * 40)
    
    symbol = "EURUSD"
    
    # Simulate market data
    market_data = {
        "price": 1.1050,
        "volume": 1500000,
        "volatility": 0.8,
        "rsi": 65.5,
        "macd": 0.0012,
        "bollinger_position": 0.7,
        "news_sentiment": 0.3,
        "economic_calendar": "High Impact",
        "time_of_day": "London Session"
    }
    
    # Extract AI features
    ai_features = await extract_ai_features(market_data)
    
    print(f"Symbol: {symbol}")
    print("Market Data:")
    for key, value in market_data.items():
        print(f"  {key}: {value}")
    
    print("\nAI Extracted Features:")
    for feature, value in ai_features.items():
        print(f"  {feature}: {value}")
    
    # Generate signal based on AI features
    ai_signal = generate_signal_from_features(ai_features, symbol)
    print(f"\nAI-Generated Signal:")
    print(f"  Type: {ai_signal['type']}")
    print(f"  Confidence: {ai_signal['confidence']:.2f}")
    print(f"  Reasoning: {ai_signal['reasoning']}")


async def simulate_ai_prediction(symbol: str) -> dict:
    """Simulate AI prediction"""
    await asyncio.sleep(0.1)  # Simulate API call delay
    
    directions = ["BUY", "SELL", "HOLD"]
    direction = random.choice(directions)
    confidence = random.uniform(0.6, 0.95)
    
    reasoning_options = {
        "BUY": [
            "Strong bullish momentum detected in price action",
            "Positive sentiment from news and economic indicators",
            "Technical indicators showing oversold conditions",
            "Institutional buying pressure identified"
        ],
        "SELL": [
            "Bearish divergence in momentum indicators",
            "Negative sentiment from geopolitical events",
            "Technical resistance level reached",
            "Profit-taking pressure from large positions"
        ],
        "HOLD": [
            "Mixed signals from technical and fundamental analysis",
            "Low volatility environment, waiting for clear direction",
            "Risk-reward ratio not favorable for entry",
            "Market consolidation phase detected"
        ]
    }
    
    price_target = 1.1050 + random.uniform(-0.01, 0.01)
    
    return {
        "direction": direction,
        "confidence": confidence,
        "reasoning": random.choice(reasoning_options[direction]),
        "price_target": price_target
    }


def simulate_ma_signal(symbol: str, current_price: float) -> dict:
    """Simulate Moving Average signal"""
    signal_types = ["BUY", "SELL", "HOLD"]
    signal_type = random.choice(signal_types)
    confidence = random.uniform(0.5, 0.8)
    
    return {
        "type": signal_type,
        "confidence": confidence,
        "price": current_price
    }


def combine_signals(ai_prediction: dict, ma_signal: dict, current_price: float) -> dict:
    """Combine AI and Moving Average signals"""
    ai_weight = 0.7
    ma_weight = 0.3
    
    # Calculate weighted confidence
    if ai_prediction["direction"] == ma_signal["type"]:
        # Signals agree
        combined_confidence = (ai_prediction["confidence"] * ai_weight + 
                             ma_signal["confidence"] * ma_weight) * 1.2  # Boost for agreement
        decision = ai_prediction["direction"]
    else:
        # Signals disagree
        combined_confidence = abs(ai_prediction["confidence"] * ai_weight - 
                                ma_signal["confidence"] * ma_weight)
        decision = ai_prediction["direction"] if ai_prediction["confidence"] > ma_signal["confidence"] else ma_signal["type"]
    
    return {
        "type": decision,
        "confidence": min(0.95, combined_confidence),
        "decision": f"AI ({ai_prediction['confidence']:.2f}) + MA ({ma_signal['confidence']:.2f}) = {decision}"
    }


def calculate_ensemble_prediction(predictions: List[dict]) -> dict:
    """Calculate ensemble prediction from multiple models"""
    buy_votes = 0
    sell_votes = 0
    hold_votes = 0
    total_confidence = 0
    total_weight = 0
    
    for pred in predictions:
        weight = pred["weight"]
        confidence = pred["confidence"]
        
        if pred["direction"] == "BUY":
            buy_votes += weight * confidence
        elif pred["direction"] == "SELL":
            sell_votes += weight * confidence
        else:
            hold_votes += weight * confidence
        
        total_confidence += confidence * weight
        total_weight += weight
    
    # Determine final direction
    if buy_votes > sell_votes and buy_votes > hold_votes:
        direction = "BUY"
        agreement = (buy_votes / (buy_votes + sell_votes + hold_votes)) * 100
    elif sell_votes > buy_votes and sell_votes > hold_votes:
        direction = "SELL"
        agreement = (sell_votes / (buy_votes + sell_votes + hold_votes)) * 100
    else:
        direction = "HOLD"
        agreement = (hold_votes / (buy_votes + sell_votes + hold_votes)) * 100
    
    return {
        "direction": direction,
        "confidence": total_confidence / total_weight if total_weight > 0 else 0,
        "agreement": agreement
    }


async def extract_ai_features(market_data: dict) -> dict:
    """Extract AI features from market data"""
    await asyncio.sleep(0.1)  # Simulate processing time
    
    features = {
        "trend_strength": random.uniform(0.3, 0.9),
        "momentum_score": random.uniform(-1.0, 1.0),
        "volatility_regime": random.choice(["Low", "Medium", "High"]),
        "market_sentiment": random.uniform(-0.8, 0.8),
        "institutional_flow": random.uniform(-0.5, 0.5),
        "correlation_strength": random.uniform(0.1, 0.9),
        "support_resistance_level": random.uniform(0.2, 0.8),
        "time_decay_factor": random.uniform(0.1, 0.9)
    }
    
    return features


def generate_signal_from_features(features: dict, symbol: str) -> dict:
    """Generate trading signal from AI features"""
    # Simple scoring system
    score = 0
    
    # Trend strength
    if features["trend_strength"] > 0.7:
        score += 2
    elif features["trend_strength"] < 0.3:
        score -= 2
    
    # Momentum
    score += features["momentum_score"] * 2
    
    # Sentiment
    score += features["market_sentiment"] * 1.5
    
    # Institutional flow
    score += features["institutional_flow"] * 1.0
    
    # Determine signal
    if score > 1.5:
        signal_type = "BUY"
        confidence = min(0.9, 0.5 + abs(score) * 0.1)
    elif score < -1.5:
        signal_type = "SELL"
        confidence = min(0.9, 0.5 + abs(score) * 0.1)
    else:
        signal_type = "HOLD"
        confidence = 0.3
    
    reasoning = f"AI analysis: Trend={features['trend_strength']:.2f}, "
    reasoning += f"Momentum={features['momentum_score']:.2f}, "
    reasoning += f"Sentiment={features['market_sentiment']:.2f}, "
    reasoning += f"Score={score:.2f}"
    
    return {
        "type": signal_type,
        "confidence": confidence,
        "reasoning": reasoning
    }
