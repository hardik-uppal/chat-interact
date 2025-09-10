#!/usr/bin/env python3
"""
Quick deployment script for the Conversation Analysis POC
"""

import os
import sys
import subprocess
import time

def check_python():
    """Check if Python 3.8+ is available"""
    try:
        version = sys.version_info
        if version.major == 3 and version.minor >= 8:
            print(f"✅ Python {version.major}.{version.minor} detected")
            return True
        else:
            print(f"❌ Python 3.8+ required, found {version.major}.{version.minor}")
            return False
    except:
        print("❌ Could not detect Python version")
        return False

def check_venv():
    """Check if virtual environment exists"""
    venv_path = "/Users/hardik/Projects/chat-interact/.venv"
    if os.path.exists(venv_path):
        print("✅ Virtual environment found")
        return True
    else:
        print("❌ Virtual environment not found")
        return False

def check_data():
    """Check if conversations.json exists"""
    if os.path.exists("conversations.json"):
        print("✅ Conversations data found")
        return True
    else:
        print("❌ conversations.json not found")
        return False

def check_neo4j():
    """Check if Neo4j is running (optional)"""
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', 7687))
        sock.close()
        
        if result == 0:
            print("✅ Neo4j detected on port 7687")
            return True
        else:
            print("⚠️  Neo4j not running (optional - app works without it)")
            return False
    except:
        print("⚠️  Could not check Neo4j status")
        return False

def run_standalone():
    """Run the standalone version"""
    print("\n🚀 Starting Standalone Version...")
    print("=" * 50)
    
    try:
        subprocess.run([
            "/Users/hardik/Projects/chat-interact/.venv/bin/python", 
            "standalone_poc.py"
        ])
    except KeyboardInterrupt:
        print("\n\n👋 Standalone version stopped")
    except Exception as e:
        print(f"❌ Error running standalone version: {e}")

def run_web_app():
    """Run the web application"""
    print("\n🚀 Starting Web Application...")
    print("=" * 50)
    print("📱 Web interface will be available at: http://localhost:5001")
    print("🛑 Press Ctrl+C to stop the server")
    print()
    
    try:
        subprocess.run([
            "/Users/hardik/Projects/chat-interact/.venv/bin/python", 
            "app.py"
        ])
    except KeyboardInterrupt:
        print("\n\n👋 Web application stopped")
    except Exception as e:
        print(f"❌ Error running web application: {e}")

def main():
    print("🔗 Conversation Analysis POC - Deployment")
    print("=" * 50)
    
    # Run checks
    checks = [
        check_python(),
        check_venv(),
        check_data()
    ]
    
    # Optional check
    neo4j_available = check_neo4j()
    
    if not all(checks):
        print("\n❌ Prerequisites not met. Please check the README.md for setup instructions.")
        return
    
    print(f"\n📊 Ready to run! Neo4j: {'Available' if neo4j_available else 'Not available'}")
    
    # Ask user what to run
    print("\nChoose an option:")
    print("1. 💻 Run Standalone Version (Command-line interface)")
    print("2. 🌐 Run Web Application (Recommended)")
    print("3. 📚 Show Quick Start Guide")
    print("4. 🚪 Exit")
    
    while True:
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            run_standalone()
            break
        elif choice == '2':
            run_web_app()
            break
        elif choice == '3':
            show_quick_start()
        elif choice == '4':
            print("👋 Goodbye!")
            break
        else:
            print("Invalid choice. Please enter 1, 2, 3, or 4.")

def show_quick_start():
    """Show quick start guide"""
    print("\n📚 Quick Start Guide")
    print("=" * 30)
    print()
    print("🌐 Web Application:")
    print("   - Go to http://localhost:5001")
    print("   - Browse conversations in the 'Conversations' tab")
    print("   - Review link suggestions in the 'Link Suggestions' tab")
    print("   - View analytics in the 'Analytics' tab")
    print("   - Search conversations in the 'Search' tab")
    print()
    print("💻 Standalone Version:")
    print("   - Interactive command-line interface")
    print("   - Explore similar conversations")
    print("   - Search functionality")
    print("   - View all conversations")
    print()
    print("🔧 Neo4j (Optional):")
    print("   - Enhances the experience with graph database features")
    print("   - See NEO4J_SETUP.md for installation instructions")
    print("   - App works fine without Neo4j")
    print()

if __name__ == "__main__":
    main()
