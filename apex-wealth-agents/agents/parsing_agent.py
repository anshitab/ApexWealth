"""
Parsing Agent: Analyzes user queries and extracts intent
"""
from typing import Dict, Any, List
from llm.llm_client import LLMClient


class ParsingAgent:
    """
    Parses user queries to extract:
    - Query type (transaction analysis, investment advice, market question, etc.)
    - Required data sources
    - Intent and context
    """
    
    def __init__(self, llm_client: LLMClient = None):
        self.llm_client = llm_client or LLMClient()
    
    def parse_query(self, user_query: str, context: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Parse user query to extract intent and requirements
        
        Returns:
            Dict with keys:
            - query_type: str (transaction_analysis, investment_advice, market_question, general_knowledge, etc.)
            - intent: str (brief description)
            - requires_knowledge: bool (needs VectorDB retrieval)
            - requires_transaction_data: bool (needs CSV/DB data)
            - requires_market_data: bool (needs real-time market data)
            - keywords: List[str] (keywords for VectorDB search)
            - risk_profile_needed: bool
        """
        context_str = ""
        if context:
            recent = context[-3:]  # Last 3 messages
            context_str = "\n".join([f"{msg.get('role', 'user')}: {msg.get('content', '')}" for msg in recent])
        
        prompt = f"""Analyze this financial query and extract structured information.

User Query: {user_query}

{f"Recent Context:\n{context_str}\n" if context_str else ""}

Determine:
1. Query type (transaction_analysis, investment_advice, market_question, general_knowledge, portfolio_question, risk_assessment)
2. Whether it requires knowledge retrieval (VectorDB) - for strategy, market insights, education
3. Whether it requires transaction data (CSV/DB) - for spending, budget, cashflow
4. Whether it requires real-time market data - for current prices, NAV, market conditions
5. Key keywords for knowledge search (if applicable)
6. Whether user risk profile is needed

Respond in JSON format:
{{
    "query_type": "string",
    "intent": "brief description",
    "requires_knowledge": true/false,
    "requires_transaction_data": true/false,
    "requires_market_data": true/false,
    "keywords": ["keyword1", "keyword2"],
    "risk_profile_needed": true/false
}}"""
        
        try:
            response = self.llm_client.complete(prompt)
            
            # Try to extract JSON from response
            import json
            import re
            
            # Find JSON in response
            json_match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
            else:
                # Fallback: create basic structure
                parsed = self._fallback_parse(user_query)
            
            return parsed
            
        except Exception as e:
            # Fallback parsing
            return self._fallback_parse(user_query)
    
    def _fallback_parse(self, query: str) -> Dict[str, Any]:
        """Fallback parsing using keyword matching"""
        query_lower = query.lower()
        
        # Determine query type
        if any(word in query_lower for word in ['spend', 'expense', 'budget', 'transaction', 'cashflow']):
            query_type = "transaction_analysis"
            requires_transaction_data = True
            requires_knowledge = False
        elif any(word in query_lower for word in ['invest', 'portfolio', 'sip', 'mutual fund', 'stock']):
            query_type = "investment_advice"
            requires_knowledge = True
            requires_transaction_data = False
        elif any(word in query_lower for word in ['market', 'price', 'nav', 'current']):
            query_type = "market_question"
            requires_market_data = True
            requires_knowledge = True
        else:
            query_type = "general_knowledge"
            requires_knowledge = True
            requires_transaction_data = False
        
        # Extract keywords
        keywords = [word for word in query_lower.split() if len(word) > 3]
        
        return {
            "query_type": query_type,
            "intent": query[:100],
            "requires_knowledge": requires_knowledge,
            "requires_transaction_data": requires_transaction_data,
            "requires_market_data": query_type == "market_question",
            "keywords": keywords[:5],
            "risk_profile_needed": "risk" in query_lower or "investment" in query_lower
        }

