## Importing libraries and files
from crewai import Task

from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from tools import search_tool, read_financial_document_tool, analyze_investment_tool, assess_investment_risks_tool

def create_tasks_with_agents(agents):
    """Create tasks with the provided agent instances"""
    
    analyze_financial_document = Task(
        description="""Analyze the financial document located at the file path: {file_path} and provide comprehensive 
        financial analysis based on the user's query: {query}. 
        
        Your analysis should include:
        1. Document verification and data extraction
        2. Key financial metrics identification
        3. Investment opportunity assessment
        4. Risk analysis and recommendations
        5. Market context and competitive positioning
        
        Use the financial document tool to read and extract data from the document at the specified file path, then provide 
        detailed, professional analysis with specific recommendations and risk assessments.""",

        expected_output="""Provide a comprehensive financial analysis report including:
        - Executive Summary
        - Key Financial Metrics and Ratios
        - Investment Opportunities and Recommendations
        - Risk Assessment and Mitigation Strategies
        - Market Analysis and Competitive Position
        - Specific Action Items and Next Steps
        
        All recommendations should be based on the actual financial data from the document and 
        current market conditions. Include confidence levels and risk ratings for each recommendation.""",

        agent=agents['financial_analyst'],
        tools=[read_financial_document_tool, search_tool],
        async_execution=False,
    )

    investment_analysis = Task(
        description="""Conduct detailed investment analysis based on the financial document at file path: {file_path} and user query: {query}.
        
        Your analysis should focus on:
        1. Financial performance evaluation
        2. Investment opportunity identification
        3. Portfolio allocation recommendations
        4. Risk-return analysis
        5. Market timing considerations
        
        Base all recommendations on the actual financial data from the document at the specified file path and current market conditions.""",

        expected_output="""Provide detailed investment recommendations including:
        - Specific investment opportunities with rationale
        - Portfolio allocation suggestions
        - Risk-return profiles for each recommendation
        - Market timing considerations
        - Diversification strategies
        - Performance expectations and timelines""",

        agent=agents['investment_advisor'],
        tools=[read_financial_document_tool, analyze_investment_tool, search_tool],
        async_execution=False,
    )

    risk_assessment = Task(
        description="""Conduct comprehensive risk assessment based on the financial document at file path: {file_path} and user query: {query}.
        
        Your risk analysis should include:
        1. Financial risk identification and quantification
        2. Market risk assessment
        3. Operational risk evaluation
        4. Regulatory and compliance risks
        5. Risk mitigation strategies and recommendations
        
        Base all risk assessments on the actual financial data from the document at the specified file path and current market conditions.""",

        expected_output="""Provide detailed risk assessment including:
        - Risk identification and categorization
        - Risk quantification and impact analysis
        - Risk mitigation strategies
        - Risk monitoring and management recommendations
        - Compliance and regulatory considerations
        - Risk-adjusted return analysis""",

        agent=agents['risk_assessor'],
        tools=[read_financial_document_tool, assess_investment_risks_tool, search_tool],
        async_execution=False,
    )

    verification = Task(
        description="""Verify and validate the financial document at file path: {file_path} to ensure it contains relevant financial data.
        
        Your verification should include:
        1. Document format and structure validation
        2. Financial data presence and quality assessment
        3. Document completeness evaluation
        4. Data integrity checks
        5. Compliance with financial reporting standards
        
        Provide detailed feedback on document quality and any issues found.""",

        expected_output="""Provide comprehensive document verification report including:
        - Document format and structure assessment
        - Financial data quality evaluation
        - Completeness and accuracy analysis
        - Compliance and regulatory assessment
        - Recommendations for document improvement
        - Overall document suitability rating""",

        agent=agents['verifier'],
        tools=[read_financial_document_tool],
        async_execution=False
    )
    
    return {
        'analyze_financial_document': analyze_financial_document,
        'investment_analysis': investment_analysis,
        'risk_assessment': risk_assessment,
        'verification': verification
    }

## Creating a task to help solve user's query
analyze_financial_document = Task(
    description="""Analyze the financial document located at the file path: {file_path} and provide comprehensive 
    financial analysis based on the user's query: {query}. 
    
    Your analysis should include:
    1. Document verification and data extraction
    2. Key financial metrics identification
    3. Investment opportunity assessment
    4. Risk analysis and recommendations
    5. Market context and competitive positioning
    
    Use the financial document tool to read and extract data from the document, then provide 
    detailed, professional analysis with specific recommendations and risk assessments.""",

    expected_output="""Provide a comprehensive financial analysis report including:
    - Executive Summary
    - Key Financial Metrics and Ratios
    - Investment Opportunities and Recommendations
    - Risk Assessment and Mitigation Strategies
    - Market Analysis and Competitive Position
    - Specific Action Items and Next Steps
    
    All recommendations should be based on the actual financial data from the document and 
    current market conditions. Include confidence levels and risk ratings for each recommendation.""",

    agent=financial_analyst,
    tools=[read_financial_document_tool, search_tool],
    async_execution=False,
)

## Creating an investment analysis task
investment_analysis = Task(
    description="""Conduct detailed investment analysis based on the financial document at file path: {file_path} and user query: {query}.
    
    Your analysis should focus on:
    1. Financial performance evaluation
    2. Investment opportunity identification
    3. Portfolio allocation recommendations
    4. Risk-return analysis
    5. Market timing considerations
    
    Base all recommendations on the actual financial data from the document at the specified file path and current market conditions.""",

    expected_output="""Provide detailed investment recommendations including:
- Specific investment opportunities with rationale
- Portfolio allocation suggestions
- Risk-return profiles for each recommendation
- Market timing considerations
- Diversification strategies
- Performance expectations and timelines""",

    agent=investment_advisor,
    tools=[read_financial_document_tool, analyze_investment_tool, search_tool],
    async_execution=False,
)

## Creating a risk assessment task
risk_assessment = Task(
    description="""Conduct comprehensive risk assessment based on the financial document at file path: {file_path} and user query: {query}.
    
    Your risk analysis should include:
    1. Financial risk identification and quantification
    2. Market risk assessment
    3. Operational risk evaluation
    4. Regulatory and compliance risks
    5. Risk mitigation strategies and recommendations
    
    Base all risk assessments on the actual financial data from the document at the specified file path and current market conditions.""",

    expected_output="""Provide detailed risk assessment including:
- Risk identification and categorization
- Risk quantification and impact analysis
- Risk mitigation strategies
- Risk monitoring and management recommendations
- Compliance and regulatory considerations
- Risk-adjusted return analysis""",

    agent=risk_assessor,
    tools=[read_financial_document_tool, assess_investment_risks_tool, search_tool],
    async_execution=False,
)

    
verification = Task(
    description="""Verify and validate the financial document at file path: {file_path} to ensure it contains relevant financial data.
    
    Your verification should include:
    1. Document format and structure validation
    2. Financial data presence and quality assessment
    3. Document completeness evaluation
    4. Data integrity checks
    5. Compliance with financial reporting standards
    
    Provide detailed feedback on document quality and any issues found.""",

    expected_output="""Provide comprehensive document verification report including:
- Document format and structure assessment
- Financial data quality evaluation
- Completeness and accuracy analysis
- Compliance and regulatory assessment
- Recommendations for document improvement
- Overall document suitability rating""",

    agent=verifier,
    tools=[read_financial_document_tool],
    async_execution=False
)