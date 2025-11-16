import subprocess
import time
import os

def run_netsh_command(command, capture_output=True):
    """Run netsh command with proper error handling"""
    try:
        result = subprocess.run(
            command,
            capture_output=capture_output,
            text=True,
            check=True,
            timeout=30
        )
        return result
    except subprocess.CalledProcessError as e:
        print(f"❌ Command failed: {' '.join(command)}")
        print(f"Error: {e}")
        return None
    except subprocess.TimeoutExpired:
        print(f"❌ Command timed out: {' '.join(command)}")
        return None

def enable_microsoft_hosted_adapter():
    """Enable the Microsoft Hosted Network Virtual Adapter"""
    try:
        print("🔄 Enabling Microsoft Hosted Network Virtual Adapter...")
        
        # First, try to disable and re-enable the hosted network feature
        run_netsh_command(["netsh", "wlan", "set", "hostednetwork", "mode=disallow"])
        time.sleep(2)
        run_netsh_command(["netsh", "wlan", "set", "hostednetwork", "mode=allow"])
        time.sleep(2)
        
        # Enable the virtual adapter in Network Connections
        result = subprocess.run(
            ["netsh", "interface", "show", "interface"],
            capture_output=True, text=True
        )
        
        if "Hosted" in result.stdout:
            for line in result.stdout.split('\n'):
                if "Hosted" in line and "Disabled" in line:
                    adapter_name = line.split("Hosted")[0].strip()
                    subprocess.run([
                        "netsh", "interface", "set", "interface", 
                        f'"{adapter_name}"', "admin=enabled"
                    ], capture_output=True)
                    print(f"✅ Enabled adapter: {adapter_name}")
        
        return True
    except Exception as e:
        print(f"⚠️ Could not enable virtual adapter: {e}")
        return False

def reset_hosted_network():
    """Completely reset the hosted network"""
    print("🔄 Resetting hosted network...")
    
    # Stop if running
    run_netsh_command(["netsh", "wlan", "stop", "hostednetwork"])
    time.sleep(3)
    
    # Disable and re-enable
    run_netsh_command(["netsh", "wlan", "set", "hostednetwork", "mode=disallow"])
    time.sleep(2)
    run_netsh_command(["netsh", "wlan", "set", "hostednetwork", "mode=allow"])
    time.sleep(2)
    
    print("✅ Network reset completed")

def check_hosted_network_status():
    """Check hosted network status"""
    result = run_netsh_command(["netsh", "wlan", "show", "hostednetwork"])
    if result and "Status                 : Started" in result.stdout:
        return True
    return False

def start_hotspot(ssid: str, password: str):
    print("🚀 Starting hotspot setup...")
    
    # Reset network first
    reset_hosted_network()
    
    # Enable the virtual adapter
    enable_microsoft_hosted_adapter()
    
    # Configure hotspot
    print("🔄 Configuring hotspot settings...")
    result = run_netsh_command([
        "netsh", "wlan", "set", "hostednetwork", 
        "mode=allow", f"ssid={ssid}", f"key={password}"
    ])
    
    if not result:
        print("❌ Failed to configure hotspot")
        return False
    
    print("✅ Hotspot configured")
    time.sleep(2)
    
    # Start hotspot
    print("🔄 Starting hotspot...")
    result = run_netsh_command(["netsh", "wlan", "start", "hostednetwork"])
    
    if result:
        print(f"✅ Hotspot '{ssid}' started successfully!")
        
        # Verify it's running
        time.sleep(3)
        if check_hosted_network_status():
            print("✅ Hotspot verification: RUNNING")
        else:
            print("⚠️ Hotspot may not be running. Checking status...")
            show_hotspot_status()
        return True
    else:
        print("❌ Failed to start hotspot")
        
        # Try alternative method
        print("🔄 Trying alternative method...")
        return start_hotspot_alternative(ssid, password)

def start_hotspot_alternative(ssid: str, password: str):
    """Alternative method using device manager approach"""
    try:
        print("🔧 Using alternative method...")
        
        # Enable through device manager using PowerShell
        ps_command = """
        Get-NetAdapter | Where-Object {$_.InterfaceDescription -like "*Hosted*"} | Enable-NetAdapter
        """
        
        subprocess.run([
            "powershell", "-Command", ps_command
        ], capture_output=True, timeout=30)
        
        time.sleep(5)
        
        # Try starting again
        result = run_netsh_command(["netsh", "wlan", "start", "hostednetwork"])
        
        if result:
            print(f"✅ Hotspot '{ssid}' started using alternative method!")
            return True
        
        return False
        
    except Exception as e:
        print(f"❌ Alternative method also failed: {e}")
        return False

def stop_hotspot():
    """Stop the hotspot"""
    result = run_netsh_command(["netsh", "wlan", "stop", "hostednetwork"])
    if result:
        print("🛑 Hotspot stopped successfully")
        return True
    else:
        print("❌ Failed to stop hotspot")
        return False

def show_hotspot_status():
    """Show detailed hotspot status"""
    print("\n" + "="*60)
    print("📊 DETAILED HOTSPOT STATUS")
    print("="*60)
    
    # Show hosted network settings
    result = run_netsh_command(["netsh", "wlan", "show", "hostednetwork"])
    if result:
        print("Hosted Network Settings:")
        print(result.stdout)
    
    # Show drivers
    result = run_netsh_command(["netsh", "wlan", "show", "drivers"])
    if result:
        print("\nWi-Fi Driver Information:")
        for line in result.stdout.split('\n'):
            if "Hosted network" in line:
                print(f"  {line.strip()}")
    
    # Show interfaces
    result = run_netsh_command(["netsh", "interface", "show", "interface"])
    if result:
        print("\nNetwork Interfaces:")
        for line in result.stdout.split('\n'):
            if "Hosted" in line or "Wi-Fi" in line:
                print(f"  {line.strip()}")

def main():
    # Check if running as administrator
    try:
        # Try to create a file in Windows directory to check admin rights
        test_file = os.path.join(os.environ['WINDIR'], 'temp_test_file.tmp')
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
    except PermissionError:
        print("❌ ADMINISTRATOR PRIVILEGES REQUIRED!")
        print("Please run this script as Administrator:")
        print("1. Right-click on Command Prompt or PowerShell")
        print("2. Select 'Run as administrator'")
        print("3. Navigate to this script and run it again")
        return

    print("🌟 WINDOWS HOTSPOT CREATOR 🌟")
    print("=" * 30)
    
    ssid = input("Enter Hotspot name (SSID): ").strip()
    password = input("Enter Hotspot password (min 8 characters): ").strip()

    if len(password) < 8:
        print("❌ Password must be at least 8 characters long.")
        return

    print(f"\nStarting hotspot: {ssid}")
    print("This may take a few seconds...")
    
    success = start_hotspot(ssid, password)
    
    if success:
        print(f"\n🎉 Hotspot '{ssid}' is ready!")
        print("💡 You can now connect devices to your hotspot")
    else:
        print(f"\n😞 Failed to start hotspot '{ssid}'")
        print("\n🔧 TROUBLESHOOTING STEPS:")
        print("1. Make sure Wi-Fi is enabled on your PC")
        print("2. Update your Wi-Fi drivers")
        print("3. Restart your PC and try again")
        print("4. Check if your antivirus is blocking the hotspot")
    
    show_hotspot_status()
    
    if success:
        input("\nPress Enter to stop the hotspot...")
        stop_hotspot()

if __name__ == "__main__":
    main()