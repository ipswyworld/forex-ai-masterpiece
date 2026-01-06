import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from textblob import TextBlob
import yfinance as yf

class StrategyFactory:
    def __init__(self, data: pd.DataFrame):
        self.df = data.copy()
        self.prepare_indicators()

    def prepare_indicators(self):
        """Manually calculates technical indicators using Pandas."""
        # Simple Moving Averages
        self.df['SMA_20'] = self.df['Close'].rolling(window=20).mean()
        self.df['SMA_50'] = self.df['Close'].rolling(window=50).mean()
        
        # Bollinger Bands (20, 2)
        rolling_mean = self.df['Close'].rolling(window=20).mean()
        rolling_std = self.df['Close'].rolling(window=20).std()
        self.df['BBU_20_2.0'] = rolling_mean + (rolling_std * 2)
        self.df['BBL_20_2.0'] = rolling_mean - (rolling_std * 2)
        self.df['BBM_20_2.0'] = rolling_mean # Middle band
        
        # RSI (14)
        delta = self.df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        self.df['RSI_14'] = 100 - (100 / (1 + rs))
        
        # Clean up NaN values created by rolling windows
        self.df.dropna(inplace=True)

    # --- 1. Trend Following (SMA Crossover) ---
    def strategy_trend_following(self):
        if len(self.df) < 2: return {"signal": "NEUTRAL", "confidence": 0}
        last_row = self.df.iloc[-1]
        
        signal = "NEUTRAL"
        confidence = 0.0
        
        if last_row['SMA_20'] > last_row['SMA_50']:
            signal = "BUY"
            confidence = 0.7
        elif last_row['SMA_20'] < last_row['SMA_50']:
            signal = "SELL"
            confidence = 0.7
            
        return {"signal": signal, "confidence": confidence, "desc": "Golden/Death Cross"}

    # --- 2. Mean Reversion (Bollinger Bands) ---
    def strategy_mean_reversion(self):
        if len(self.df) < 2: return {"signal": "NEUTRAL", "confidence": 0}
        last_row = self.df.iloc[-1]
        price = last_row['Close']
        lower = last_row['BBL_20_2.0']
        upper = last_row['BBU_20_2.0']
        
        signal = "NEUTRAL"
        confidence = 0.0
        
        if price < lower:
            signal = "BUY" # Price is too low, expect bounce
            confidence = 0.8
        elif price > upper:
            signal = "SELL" # Price is too high, expect drop
            confidence = 0.8
            
        return {"signal": signal, "confidence": confidence, "desc": "Bollinger Bounce"}

    # --- 3. RSI Scalping (Overbought/Oversold) ---
    def strategy_scalping(self):
        if len(self.df) < 2: return {"signal": "NEUTRAL", "confidence": 0}
        last_row = self.df.iloc[-1]
        rsi = last_row['RSI_14']
        
        signal = "NEUTRAL"
        if rsi < 30:
            signal = "BUY"
        elif rsi > 70:
            signal = "SELL"
            
        return {"signal": signal, "confidence": abs(50-rsi)/50, "desc": "RSI Extremes"}

    # --- 4. AI Prediction (Random Forest) ---
    def strategy_ai_ml(self):
        if len(self.df) < 50: return {"signal": "NEUTRAL", "confidence": 0, "desc": "Not enough data"}
        
        # Feature Engineering
        features = ['SMA_20', 'SMA_50', 'RSI_14', 'BBM_20_2.0']
        X = self.df[features]
        # Target: 1 if next candle closed higher, 0 else
        y = (self.df['Close'].shift(-1) > self.df['Close']).astype(int)
        
        # Train on past data (excluding last row which has no target)
        # We handle NaN via dropna in init, but need to be careful with shift
        X_train = X.iloc[:-1]
        y_train = y.iloc[:-1]
        
        model = RandomForestClassifier(n_estimators=50, random_state=42)
        model.fit(X_train, y_train)
        
        # Predict current state
        last_features = X.iloc[[-1]]
        prediction = model.predict(last_features)[0]
        prob = model.predict_proba(last_features)[0][1] # Prob of class 1 (Up)
        
        if prediction == 1:
            return {"signal": "BUY", "confidence": prob, "desc": "Random Forest ML"}
        else:
            return {"signal": "SELL", "confidence": 1-prob, "desc": "Random Forest ML"}

    # --- 5. News Sentiment (Simulated) ---
    def strategy_news_sentiment(self):
        # In a real app, this would fetch from an API
        # Here we simulate headlines based on recent price action
        recent_return = self.df['Close'].pct_change().iloc[-1]
        
        mock_headline = ""
        if recent_return > 0.005:
            mock_headline = "Economy showing strong signs of recovery, currency rallies."
        elif recent_return < -0.005:
            mock_headline = "Inflation fears grip market, currency tumbles."
        else:
            mock_headline = "Market waits for Fed decision, trading sideways."
            
        analysis = TextBlob(mock_headline)
        polarity = analysis.sentiment.polarity
        
        signal = "NEUTRAL"
        if polarity > 0.1: signal = "BUY"
        if polarity < -0.1: signal = "SELL"
        
        return {"signal": signal, "confidence": abs(polarity), "desc": f"NLP: {mock_headline[:30]}..."}

    # --- 6. Statistical (Volatility) ---
    def strategy_statistical(self):
        # Calculate Z-Score of the last close relative to rolling mean
        window = 20
        roll_mean = self.df['Close'].rolling(window).mean()
        roll_std = self.df['Close'].rolling(window).std()
        z_score = (self.df['Close'] - roll_mean) / roll_std
        
        last_z = z_score.iloc[-1]
        
        signal = "NEUTRAL"
        if last_z < -2: signal = "BUY" # 2 Sigma event
        if last_z > 2: signal = "SELL"
        
        return {"signal": signal, "confidence": min(abs(last_z)/3, 1.0), "desc": "Statistical Z-Score"}

    # --- Master Logic ---
    def get_best_option(self):
        strategies = [
            self.strategy_trend_following(),
            self.strategy_mean_reversion(),
            self.strategy_scalping(),
            self.strategy_ai_ml(),
            self.strategy_news_sentiment(),
            self.strategy_statistical()
        ]
        
        # Vote Logic
        buy_score = 0
        sell_score = 0
        
        results = []
        
        for strat in strategies:
            if strat['signal'] == "BUY": buy_score += strat['confidence']
            if strat['signal'] == "SELL": sell_score += strat['confidence']
            results.append(strat)
            
        final_verdict = "WAIT"
        if buy_score > sell_score and buy_score > 1.5: final_verdict = "STRONG BUY"
        elif sell_score > buy_score and sell_score > 1.5: final_verdict = "STRONG SELL"
        
        return final_verdict, results