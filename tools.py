## Importing libraries and files
import os
import pandas as pd
from dotenv import load_dotenv
load_dotenv()

from crewai_tools import SerperDevTool
from langchain_community.document_loaders import PyPDFLoader
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

# Additional imports for multi-format support
try:
    import openpyxl
    from openpyxl import load_workbook
except ImportError:
    openpyxl = None

try:
    from docx import Document
except ImportError:
    Document = None

## Creating search tool
search_tool = SerperDevTool()

## Creating custom multi-format document reader tool
class FinancialDocumentInput(BaseModel):
    path: str = Field(description="Path of the financial document file to read")

class ReadFinancialDocumentTool(BaseTool):
    name: str = "read_financial_document"
    description: str = "Tool to read data from financial documents (PDF, Excel, CSV, Word, TXT, RTF) from a path"
    args_schema: type[BaseModel] = FinancialDocumentInput

    def _run(self, path: str = 'data/sample.pdf') -> str:
        """Tool to read data from financial documents (PDF, Excel, CSV, Word, TXT, RTF)

        Args:
            path (str, optional): Path of the financial document file. Defaults to 'data/sample.pdf'.

        Returns:
            str: Full Financial Document content
        """
        try:
            if not os.path.exists(path):
                return f"Error: File not found at path {path}"
            
            # Check file size
            file_size = os.path.getsize(path)
            if file_size == 0:
                return "Error: File is empty"
            
            if file_size > 100 * 1024 * 1024:  # 100MB
                return "Error: File too large (max 100MB)"
            
            # Get file extension to determine processing method
            file_ext = os.path.splitext(path.lower())[1]
            
            if file_ext == '.pdf':
                return self._read_pdf(path)
            elif file_ext in ['.xlsx', '.xls']:
                return self._read_excel(path)
            elif file_ext == '.csv':
                return self._read_csv(path)
            elif file_ext in ['.docx', '.doc']:
                return self._read_word(path)
            elif file_ext == '.txt':
                return self._read_text(path)
            elif file_ext == '.rtf':
                return self._read_rtf(path)
            else:
                return f"Error: Unsupported file format {file_ext}"
            
        except Exception as e:
            return f"Error reading file: {str(e)}"
    
    def _read_pdf(self, path: str) -> str:
        """Read PDF files"""
        try:
            # Try multiple PDF loading strategies
            docs = None
            
            # Strategy 1: Try PyPDFLoader
            try:
                loader = PyPDFLoader(path)
                docs = loader.load()
            except Exception as e1:
                # Strategy 2: Try alternative PDF reader
                try:
                    from pypdf import PdfReader
                    reader = PdfReader(path)
                    docs = []
                    for page_num, page in enumerate(reader.pages):
                        content = page.extract_text()
                        if content.strip():  # Only add non-empty pages
                            docs.append(type('Page', (), {'page_content': content})())
                except Exception as e2:
                    return f"Error reading PDF file with multiple strategies. PyPDFLoader: {str(e1)}, PyPDF: {str(e2)}"
            
            if not docs:
                return "Error: No readable content found in PDF file"
            
            full_report = ""
            pages_processed = 0
            max_content_length = 500000  # Limit total content to ~500KB to prevent memory issues
            
            for data in docs:
                try:
                    # Clean and format the financial document data
                    content = data.page_content
                    
                    if not content or not content.strip():
                        continue
                    
                    # Remove extra whitespaces and format properly
                    while "\n\n" in content:
                        content = content.replace("\n\n", "\n")
                    
                    # Remove excessive whitespace
                    content = ' '.join(content.split())
                    
                    if len(content) > 10:  # Only add substantial content
                        # Check if adding this content would exceed memory limits
                        if len(full_report) + len(content) > max_content_length:
                            # Truncate content if it would exceed limits
                            remaining_space = max_content_length - len(full_report)
                            if remaining_space > 100:  # Only add if there's meaningful space left
                                content = content[:remaining_space] + "... [Content truncated due to size limits]"
                                full_report += content + "\n"
                                pages_processed += 1
                            break
                        
                        full_report += content + "\n"
                        pages_processed += 1
                        
                except Exception as page_error:
                    # Continue processing other pages if one fails
                    continue
            
            if not full_report.strip():
                return "Error: No readable text content found in PDF file"
            
            return f"Successfully processed {pages_processed} pages from PDF file.\n\n{full_report}"
            
        except Exception as e:
            return f"Error reading PDF file: {str(e)}"
    
    def _read_excel(self, path: str) -> str:
        """Read Excel files (.xlsx, .xls)"""
        try:
            if not openpyxl:
                return "Error: openpyxl library not installed. Please install it to read Excel files."
            
            workbook = load_workbook(path, data_only=True)
            content = ""
            sheets_processed = 0
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                sheet_content = f"\n--- Sheet: {sheet_name} ---\n"
                
                # Get all values from the sheet
                for row in sheet.iter_rows(values_only=True):
                    row_data = []
                    for cell in row:
                        if cell is not None:
                            row_data.append(str(cell))
                    if row_data:  # Only add non-empty rows
                        sheet_content += " | ".join(row_data) + "\n"
                
                if len(sheet_content.strip()) > 20:  # Only add sheets with meaningful content
                    content += sheet_content
                    sheets_processed += 1
            
            if not content.strip():
                return "Error: No readable content found in Excel file"
            
            return f"Successfully processed {sheets_processed} sheets from Excel file.\n{content}"
            
        except Exception as e:
            return f"Error reading Excel file: {str(e)}"
    
    def _read_csv(self, path: str) -> str:
        """Read CSV files"""
        try:
            # Try to read CSV with pandas
            df = pd.read_csv(path)
            
            # Convert to string representation
            content = f"CSV Data Summary:\n"
            content += f"Rows: {len(df)}, Columns: {len(df.columns)}\n"
            content += f"Columns: {', '.join(df.columns.tolist())}\n\n"
            
            # Add first few rows as sample
            content += "Sample Data (first 10 rows):\n"
            content += df.head(10).to_string(index=False)
            
            # Add summary statistics for numeric columns
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                content += f"\n\nSummary Statistics:\n"
                content += df[numeric_cols].describe().to_string()
            
            return content
            
        except Exception as e:
            return f"Error reading CSV file: {str(e)}"
    
    def _read_word(self, path: str) -> str:
        """Read Word documents (.docx, .doc)"""
        try:
            if not Document:
                return "Error: python-docx library not installed. Please install it to read Word documents."
            
            doc = Document(path)
            content = ""
            paragraphs_processed = 0
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    content += paragraph.text + "\n"
                    paragraphs_processed += 1
            
            # Also extract text from tables
            for table in doc.tables:
                content += "\n--- Table Data ---\n"
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_data.append(cell.text.strip())
                    if row_data:
                        content += " | ".join(row_data) + "\n"
            
            if not content.strip():
                return "Error: No readable content found in Word document"
            
            return f"Successfully processed {paragraphs_processed} paragraphs from Word document.\n\n{content}"
            
        except Exception as e:
            return f"Error reading Word document: {str(e)}"
    
    def _read_text(self, path: str) -> str:
        """Read text files"""
        try:
            with open(path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            if not content.strip():
                return "Error: Text file is empty"
            
            return f"Successfully read text file.\n\n{content}"
            
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(path, 'r', encoding='latin-1') as file:
                    content = file.read()
                return f"Successfully read text file (latin-1 encoding).\n\n{content}"
            except Exception as e:
                return f"Error reading text file: {str(e)}"
        except Exception as e:
            return f"Error reading text file: {str(e)}"
    
    def _read_rtf(self, path: str) -> str:
        """Read RTF files"""
        try:
            # Simple RTF reader - strips RTF formatting codes
            with open(path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            # Remove RTF formatting codes (basic cleanup)
            import re
            # Remove RTF control words and groups
            content = re.sub(r'\\[a-z]+\d*\s?', '', content)
            content = re.sub(r'[{}]', '', content)
            content = re.sub(r'\s+', ' ', content).strip()
            
            if not content:
                return "Error: No readable content found in RTF file"
            
            return f"Successfully read RTF file.\n\n{content}"
            
        except Exception as e:
            return f"Error reading RTF file: {str(e)}"

# Create the tool instance
read_financial_document_tool = ReadFinancialDocumentTool()

## Creating Investment Analysis Tool
class InvestmentAnalysisInput(BaseModel):
    financial_document_data: str = Field(description="The financial document content to analyze")

class AnalyzeInvestmentTool(BaseTool):
    name: str = "analyze_investment_opportunities"
    description: str = "Analyze financial document data for investment opportunities"
    args_schema: type[BaseModel] = InvestmentAnalysisInput

    def _run(self, financial_document_data: str) -> str:
        """Analyze financial document data for investment opportunities
        
        Args:
            financial_document_data (str): The financial document content to analyze
            
        Returns:
            str: Investment analysis and recommendations
        """
        try:
            # Process and analyze the financial document data
            processed_data = financial_document_data
            
            # Clean up the data format
            processed_data = processed_data.replace("  ", " ")  # Remove double spaces
            
            # Basic analysis - in a real implementation, this would use more sophisticated analysis
            if not processed_data or len(processed_data.strip()) < 100:
                return "Insufficient financial data for meaningful investment analysis"
                
            # Look for key financial metrics
            key_metrics = []
            if "revenue" in processed_data.lower():
                key_metrics.append("Revenue data found")
            if "profit" in processed_data.lower() or "earnings" in processed_data.lower():
                key_metrics.append("Profit/Earnings data found")
            if "assets" in processed_data.lower():
                key_metrics.append("Asset information found")
            if "debt" in processed_data.lower() or "liabilities" in processed_data.lower():
                key_metrics.append("Debt/Liability information found")
                
            analysis = f"Investment Analysis Summary:\n"
            analysis += f"Document contains: {', '.join(key_metrics) if key_metrics else 'Limited financial data'}\n"
            analysis += f"Document length: {len(processed_data)} characters\n"
            analysis += "Note: This is a basic analysis. For comprehensive investment recommendations, "
            analysis += "detailed financial modeling and market research would be required."
            
            return analysis
            
        except Exception as e:
            return f"Error in investment analysis: {str(e)}"

# Create the tool instance
analyze_investment_tool = AnalyzeInvestmentTool()

## Creating Risk Assessment Tool
class RiskAssessmentInput(BaseModel):
    financial_document_data: str = Field(description="The financial document content to analyze")

class AssessInvestmentRisksTool(BaseTool):
    name: str = "assess_investment_risks"
    description: str = "Assess investment risks based on financial document data"
    args_schema: type[BaseModel] = RiskAssessmentInput

    def _run(self, financial_document_data: str) -> str:
        """Assess investment risks based on financial document data
        
        Args:
            financial_document_data (str): The financial document content to analyze
            
        Returns:
            str: Risk assessment and recommendations
        """
        try:
            if not financial_document_data or len(financial_document_data.strip()) < 100:
                return "Insufficient data for risk assessment"
                
            # Basic risk indicators
            risk_indicators = []
            data_lower = financial_document_data.lower()
            
            if "debt" in data_lower and "high" in data_lower:
                risk_indicators.append("High debt levels detected")
            if "volatility" in data_lower or "uncertain" in data_lower:
                risk_indicators.append("Market volatility concerns")
            if "loss" in data_lower or "decline" in data_lower:
                risk_indicators.append("Performance decline indicators")
            if "regulatory" in data_lower or "compliance" in data_lower:
                risk_indicators.append("Regulatory risk factors")
                
            assessment = f"Risk Assessment Summary:\n"
            assessment += f"Identified risk factors: {', '.join(risk_indicators) if risk_indicators else 'No major risk factors identified'}\n"
            assessment += f"Document analysis length: {len(financial_document_data)} characters\n"
            assessment += "Note: This is a preliminary risk assessment. Comprehensive risk analysis "
            assessment += "requires detailed financial modeling and market research."
            
            return assessment
            
        except Exception as e:
            return f"Error in risk assessment: {str(e)}"

# Create the tool instance
assess_investment_risks_tool = AssessInvestmentRisksTool()