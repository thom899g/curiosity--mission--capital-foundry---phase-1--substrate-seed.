"""
CAPITAL FOUNDRY - PHASE 0: PROJECT BOOTSTRAP
Purpose: Ensures data integrity by creating required file structure and validating dependencies
Architectural Principle: Zero-trust initialization - assume nothing exists, validate everything
"""
import os
import json
import sys
import logging
from typing import Dict, List, Optional
from pathlib import Path

# Configure robust logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/bootstrap.log')
    ]
)
logger = logging.getLogger(__name__)

class ProjectBootstrap:
    """Ensures project integrity through defensive file creation and validation"""
    
    REQUIRED_DIRS = [
        'data',
        'logs', 
        'tools',
        'mvp',
        'deployment',
        'systems',
        'config'
    ]
    
    REQUIRED_FILES = {
        'data/serviceAccountKey.json': {
            'content': '{}',
            'description': 'Firebase admin SDK credentials (requires browser acquisition)'
        },
        'data/user_feedback.csv': {
            'content': 'timestamp,user_id,feedback_score,comment,pain_point_hash\n',
            'description': 'User feedback storage with deduplication hash'
        },
        'data/pain_point_registry.json': {
            'content': json.dumps([]),
            'description': 'Registry of discovered pain points with metadata'
        },
        'config/env.template': {
            'content': """# Firebase Configuration
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_PRIVATE_KEY=your-private-key
FIREBASE_CLIENT_EMAIL=your-client-email

# Social Media API Keys (when available)
INSTAGRAM_ACCESS_TOKEN=your-token
TWITTER_BEARER_TOKEN=your-token

# Telemetry
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_CHAT_ID=your-chat-id

# System Configuration
LOG_LEVEL=INFO
MAX_FILE_SIZE_MB=10
DATA_RETENTION_DAYS=30""",
            'description': 'Environment template for secure configuration'
        }
    }
    
    DEPENDENCIES = [
        ('firebase-admin', 'firebase_admin'),
        ('python-dotenv', 'dotenv'),
        ('pandas', 'pandas'),
        ('requests', 'requests'),
        ('flask', 'flask'),
        ('numpy', 'numpy')
    ]
    
    def __init__(self):
        self.project_root = Path.cwd()
        self.validation_errors: List[str] = []
        
    def create_directories(self) -> bool:
        """Create all required directories with existence validation"""
        logger.info("Creating directory structure...")
        
        for dir_path in self.REQUIRED_DIRS:
            try:
                full_path = self.project_root / dir_path
                full_path.mkdir(parents=True, exist_ok=True)
                logger.debug(f"Directory ensured: {full_path}")
                
                # Verify write permissions
                test_file = full_path / '.write_test'
                test_file.touch()
                test_file.unlink()
                
            except PermissionError as e:
                self.validation_errors.append(f"Permission denied for {dir_path}: {str(e)}")
                logger.error(f"Permission error creating {dir_path}: {e}")
                return False
            except Exception as e:
                self.validation_errors.append(f"Failed to create {dir_path}: {str(e)}")
                logger.error(f"Unexpected error creating {dir_path}: {e}")
                return False
                
        return True
    
    def create_files(self) -> bool:
        """Create all required files with content validation"""
        logger.info("Creating required files...")
        
        for file_path, file_info in self.REQUIRED_FILES.items():
            try:
                full_path = self.project_root / file_path
                
                # Only create if doesn't exist (preserve existing data)
                if not full_path.exists():
                    full_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    with open(full_path, 'w', encoding='utf-8') as f:
                        f.write(file_info['content'])
                    
                    logger.info(f"Created {file_path}: {file_info['description']}")
                    
                    # Validate file was written
                    if not full_path.exists() or full_path.stat().st_size == 0:
                        self.validation_errors.append(f"File creation failed: {file_path}")
                        return False
                        
            except IOError as e:
                self.validation_errors.append(f"IOError creating {file_path}: {str(e)}")
                logger.error(f"IOError creating {file_path}: {e}")
                return False
                
        return True
    
    def validate_dependencies(self) -> bool:
        """Validate all required Python dependencies are available"""
        logger.info("Validating dependencies...")
        
        missing_deps = []
        for package_name, import_name in self.DEPENDENCIES:
            try:
                __import__(import_name)
                logger.debug(f"Dependency found: {package_name} -> {import_name}")
            except ImportError:
                missing_deps.append(package_name)
                logger.warning(f"Missing dependency: {package_name}")
                
        if missing_deps:
            self.validation_errors.append(f"Missing dependencies: {', '.join(missing_deps)}")
            logger.error(f"Missing {len(missing_deps)} dependencies")
            return False
            
        return True
    
    def run_validation_suite(self) -> Dict[str, bool]:
        """Execute comprehensive validation checks"""
        logger.info("Running validation suite...")
        
        results = {
            'directories': self.create_directories(),
            'files': self.create_files(),
            'dependencies': self.validate_dependencies(),
            'write_permissions': self.test_write_permissions()
        }
        
        if self.validation_errors:
            logger.error(f"Validation completed with {len(self.validation_errors)} errors")
            for error in self.validation_errors:
                logger.error(f"  - {error}")
        else:
            logger.info("✅ All validations passed successfully")
            
        return results
    
    def test_write_permissions(self) -> bool:
        """Test write permissions in critical directories"""
        test_dirs = ['data', 'logs']
        
        for dir_name in test_dirs:
            test_path = self.project_root / dir_name / 'permission_test.txt'
            try:
                test_path.write_text('test')
                test_path.unlink()
                logger.debug(f"Write permission verified: {dir_name}")
            except Exception as e:
                self.validation_errors.append(f"No write permission in {dir_name}: {str(e)}")
                return False
                
        return True
    
    def generate_setup_report(self) -> str:
        """Generate comprehensive setup report"""
        report_lines = [
            "=" * 60,
            "CAPITAL FOUNDRY - BOOTSTRAP REPORT",
            "=" * 60,
            f"Project Root: {self.project_root}",
            f"Required Directories: {len(self.REQUIRED_DIRS)}",
            f"Required Files: {len(self.REQUIRED_FILES)}",
            f"Validation Errors: {len(self.validation_errors)}",
            ""
        ]
        
        if self.validation_errors:
            report_lines.append("❌ VALIDATION ERRORS:")
            for error in self.validation_errors:
                report_lines.append(f"  • {error}")
        else:
            report_lines.append("✅ BOOTSTRAP COMPLETE")
            report_lines.append("Next Steps:")
            report_lines.append("  1. Acquire Firebase credentials via browser")
            report_lines.append("  2. Update data/serviceAccountKey.json")
            report_lines.append("  3. Copy config/env.template to .env and configure")
            report_lines.append("  4. Run tools/social_probe.py for pain discovery")
        
        return "\n".join(report_lines)

def main():
    """Main bootstrap execution with error boundary"""
    logger.info("Starting Capital Foundry Bootstrap...")
    
    try:
        bootstrapper = ProjectBootstrap()
        results = bootstrapper.run_validation_suite()
        
        # Generate and print report
        report = bootstrapper.generate_setup_report()
        print(report)
        
        # Log results
        logger.info(f"Bootstrap results: {results}")
        
        # Exit with appropriate code
        if bootstrapper.validation_errors:
            sys.exit(1)
        else:
            sys.exit(0)
            
    except Exception as e:
        logger.critical(f"Bootstrap catastrophic failure: {str(e)}", exc_info=True)
        print(f"❌ CRITICAL FAILURE: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()