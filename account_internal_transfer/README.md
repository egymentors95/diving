# Account Internal Transfer

## Overview
This module provides functionality to manage internal transfers between different journals (bank accounts, cash registers, etc.) in Odoo.

## Features
- **Easy Transfer Creation**: Simple form to create transfers between journals
- **Automatic Journal Entries**: Automatically generates accounting entries when transfers are confirmed
- **State Management**: Track transfer states (Draft, Confirmed, Cancelled)
- **Security**: Proper access rights for users and managers
- **Reporting**: Search and filter transfers by various criteria
- **Company Support**: Multi-company compatible

## Fields
- **Label**: Description or reference for the transfer
- **Date**: Date of the transfer
- **Source Journal**: Journal from which money is transferred
- **Destination Journal**: Journal to which money is transferred  
- **Amount**: Amount to transfer
- **Currency**: Currency of the transfer
- **State**: Current state of the transfer
- **Notes**: Additional notes

## Usage
1. Go to Accounting > Internal Transfers > Internal Transfers
2. Create a new transfer by clicking "Create"
3. Fill in the required fields:
   - Label (description)
   - Date
   - Source and destination journals
   - Amount
4. Save and click "Confirm" to process the transfer
5. The system will automatically create journal entries

## Security
- **Account Users**: Can read, write, and create transfers
- **Account Managers**: Full access including delete permissions

## Technical Details
- Model: `account.internal.transfer`
- Depends on: account, base, mail
- Compatible with: Odoo 18.0+

## Installation
1. Copy the module to your Odoo addons directory
2. Update the apps list
3. Install the "Account Internal Transfer" module

## License
LGPL-3
