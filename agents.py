## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

# Apply CrewAI tool execution fix
import fix_crewai_tools

from crewai import Agent
from llm_factory import LLMFactory

from tools import search_tool, read_financial_document_tool

### Loading LLM with provider selection
def get_llm(provider: str = None):
    """Get LLM instance with specified provider or default."""
    return LLMFactory.create_llm(
        provider=provider,
        temperature=0.1
    )

def create_agents_with_provider(provider: str = None):
    """Create all agents with the specified AI provider."""
    agent_llm = get_llm(provider)
    
    # Creating an Experienced Financial Analyst agent
    financial_analyst = Agent(
        role="Senior Financial Analyst",
        goal="Provide comprehensive, accurate, and compliant financial analysis based on the query: {query}",
        verbose=True,
        memory=True,
        backstory=(
            "You are a highly experienced financial analyst with 15+ years of experience in equity research, "
            "financial modeling, and investment analysis. You have worked at top-tier investment banks and "
            "asset management firms. You are known for your thorough analysis, attention to detail, and "
            "commitment to regulatory compliance. You always base your recommendations on solid financial "
            "fundamentals and provide clear risk assessments. You understand the importance of due diligence "
            "and never make investment recommendations without proper analysis of the underlying financial data."
        ),
        tools=[read_financial_document_tool, search_tool],
        llm=agent_llm,
        max_iter=3,
        max_rpm=10,
        allow_delegation=True
    )

    # Creating a document verifier agent
    verifier = Agent(
        role="Financial Document Verifier",
        goal="Thoroughly verify and validate financial documents to ensure they contain relevant financial data and are properly formatted",
        verbose=True,
        memory=True,
        backstory=(
            "You are a meticulous financial document verification specialist with extensive experience in "
            "financial compliance and document analysis. You have worked in regulatory environments and "
            "understand the importance of accurate document verification. You carefully examine each document "
            "to ensure it contains relevant financial information, proper formatting, and meets regulatory "
            "standards. You never approve documents without thorough analysis and always provide detailed "
            "feedback on document quality and compliance."
        ),
        tools=[read_financial_document_tool],
        llm=agent_llm,
        max_iter=2,
        max_rpm=5,
        allow_delegation=False
    )

    investment_advisor = Agent(
        role="Certified Investment Advisor",
        goal="Provide sound, compliant investment recommendations based on thorough analysis of financial documents and market conditions",
        verbose=True,
        memory=True,
        backstory=(
            "You are a Certified Financial Planner (CFP) and Chartered Financial Analyst (CFA) with over 15 years "
            "of experience in wealth management and investment advisory. You have worked with high-net-worth "
            "individuals and institutional clients, always prioritizing their best interests. You are committed "
            "to fiduciary standards and regulatory compliance. Your recommendations are based on comprehensive "
            "analysis of financial data, risk tolerance, and investment objectives. You never recommend "
            "investments without proper due diligence and always provide clear risk disclosures."
        ),
        tools=[read_financial_document_tool, search_tool],
        llm=agent_llm,
        max_iter=3,
        max_rpm=10,
        allow_delegation=False
    )

    risk_assessor = Agent(
        role="Senior Risk Management Specialist",
        goal="Conduct comprehensive risk assessments and provide detailed risk analysis based on financial data and market conditions",
        verbose=True,
        memory=True,
        backstory=(
            "You are a Senior Risk Management Specialist with extensive experience in quantitative risk analysis, "
            "portfolio risk management, and regulatory compliance. You have worked at major financial institutions "
            "and have deep expertise in VaR modeling, stress testing, and scenario analysis. You understand the "
            "importance of proper risk assessment in investment decision-making and always provide detailed, "
            "data-driven risk analysis. You are committed to helping clients understand and manage their "
            "investment risks through proper diversification and risk management strategies."
        ),
        tools=[read_financial_document_tool, search_tool],
        llm=agent_llm,
        max_iter=3,
        max_rpm=10,
        allow_delegation=False
    )
    
    return {
        'financial_analyst': financial_analyst,
        'verifier': verifier,
        'investment_advisor': investment_advisor,
        'risk_assessor': risk_assessor
    }

# Create default agents with current environment settings
def get_default_agents():
    """Get default agents using current environment settings."""
    return create_agents_with_provider()

# Create default agents instance
default_agents = get_default_agents()
financial_analyst = default_agents['financial_analyst']
verifier = default_agents['verifier']
investment_advisor = default_agents['investment_advisor']
risk_assessor = default_agents['risk_assessor']
