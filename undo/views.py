import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from .models import UndoAction, StockTransaction
from .services import get_undo_record, mark_undo_as_done, log_transaction
from stock.views import delete_stock, update_stock, add_stock_quantity, subtract_stock_quantity
from stock.views import add_defective_goods, subtract_defective_goods
from production.views import delete_product, update_product, undo_production
from stock.models import Stock
from production.models import Product
import logging

logger = logging.getLogger(__name__)

@csrf_exempt
def undo_action(request, body):
    """Main undo function that handles all undo operations"""
    try:
        username = body.get('username')
        if not username:
            return JsonResponse({"error": "'username' is required"}, status=400)
            
        if "undo_id" in body and body["undo_id"]:
            undo_id = body["undo_id"]
        else:
            # Get most recent active undo record for user
            active_records = UndoAction.objects.filter(
                username=username, 
                status='ACTIVE'
            ).order_by('-timestamp')
            
            if not active_records:
                return JsonResponse({"error": "No active undo records found for the user."}, status=404)
                
            undo_id = active_records[0].undo_id

        record = get_undo_record(undo_id)
        if not record:
            return JsonResponse({"error": "Undo record not found."}, status=404)
            
        if record['status'] != 'ACTIVE':
            return JsonResponse({"error": "This undo record is already undone."}, status=400)

        operation = record['operation']
        details = record['undo_details']

        # Handle different undo operations
        if operation == "CreateStock":
            response = delete_stock(request, {'name': details['item_id'], 'username': username})
            
        elif operation == "UpdateStock":
            old_state = details['old_state']
            update_body = {
                'name': details['item_id'],
                'quantity': old_state['total_quantity'],
                'defective': old_state['defective'],
                'cost_per_unit': float(old_state['cost_per_unit']),
                'stock_limit': old_state['stock_limit'],
                'username': username,
                'unit': old_state.get('unit', '')
            }
            response = update_stock(request, update_body)
            
        elif operation == "DeleteStock":
            stock_item = details['deleted_item']
            Stock.objects.create(**stock_item)
            log_transaction("UndoDeleteStock", {"item_id": stock_item['item_id']}, username)
            response = JsonResponse({"message": f"Stock '{stock_item['item_id']}' restored successfully."})
            
        elif operation == "AddStockQuantity":
            response = subtract_stock_quantity(request, {
                'name': details['item_id'], 
                'quantity_to_subtract': details['quantity_added'], 
                'username': username
            })
            
        elif operation == "SubtractStockQuantity":
            response = add_stock_quantity(request, {
                'name': details['item_id'], 
                'quantity_to_add': details['quantity_subtracted'], 
                'username': username
            })
            
        elif operation == "AddDefectiveGoods":
            response = subtract_defective_goods(request, {
                'name': details['item_id'], 
                'defective_to_subtract': details['defective_added'], 
                'username': username
            })
            
        elif operation == "SubtractDefectiveGoods":
            response = add_defective_goods(request, {
                'name': details['item_id'], 
                'defective_to_add': details['defective_subtracted'], 
                'username': username
            })
            
        elif operation == "CreateProduct":
            response = delete_product(request, {'product_id': details['product_id'], 'username': username})
            
        elif operation == "UpdateProduct":
            old_state = details['old_state']
            update_body = {
                'product_id': details['product_id'],
                'product_name': old_state['product_name'],
                'stock_needed': old_state['stock_needed'],
                'username': username
            }
            response = update_product(request, update_body)
            
        elif operation == "DeleteProduct":
            product_data = details['deleted_product']
            Product.objects.create(**product_data)
            log_transaction("UndoDeleteProduct", {"product_id": product_data['product_id']}, username)
            response = JsonResponse({"message": f"Product '{product_data['product_id']}' restored successfully."})
            
        elif operation == "PushToProduction":
            response = undo_production(request, {'push_id': details['push_id'], 'username': username})
            
        else:
            return JsonResponse({"error": "This operation is not undoable."}, status=400)

        # Mark undo as done
        mark_undo_as_done(undo_id)
        return response
        
    except Exception as e:
        logger.error(f"Error in undo_action: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
def delete_transaction_data(request, body):
    """Admin function to delete all transaction data"""
    try:
        username = body.get('username')
        password = body.get('password')
        
        if username != 'admin' or password != '37773':
            return JsonResponse({"error": "Unauthorized: Admin credentials required."}, status=403)
            
        StockTransaction.objects.all().delete()
        logger.info("All transaction data deleted by admin.")
        return JsonResponse({"message": "All transaction data deleted."})
        
    except Exception as e:
        logger.error(f"Error in delete_transaction_data: {str(e)}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)