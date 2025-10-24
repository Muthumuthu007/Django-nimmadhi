import json
import uuid
import logging
from decimal import Decimal
from datetime import datetime, timedelta
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

logger = logging.getLogger(__name__)

# TODO: Import DynamoDB utilities or replace with Django ORM
# from .services import dynamodb_service

@csrf_exempt
@require_http_methods(["POST"])
def create_group(request):
    """Create a new group - converted from Lambda create_group function"""
    try:
        body = json.loads(request.body)
        
        if 'name' not in body:
            return JsonResponse({"error": "'name' is required"}, status=400)

        name = body['name']
        parent_id = body.get('parent_id')  # may be None
        group_id = str(uuid.uuid4())

        # TODO: migrate to Django ORM or RDS model
        # Group.objects.create(
        #     group_id=group_id,
        #     name=name,
        #     parent_id=parent_id
        # )
        
        logger.info(f"Group created: {group_id} ('{name}', parent={parent_id})")

        return JsonResponse({
            "message": "Group created successfully",
            "group_id": group_id,
            "name": name,
            "parent_id": parent_id
        })
        
    except Exception as e:
        logger.error(f"Error in create_group: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def delete_group(request):
    """Delete group - converted from Lambda delete_group function"""
    try:
        body = json.loads(request.body)
        
        if 'group_id' not in body:
            return JsonResponse({"error": "'group_id' is required"}, status=400)

        group_id = body['group_id']
        
        # TODO: migrate to Django ORM or RDS model
        # group = Group.objects.filter(group_id=group_id).first()
        # if not group:
        #     return JsonResponse({"error": "Group not found"}, status=404)
        # group.delete()

        logger.info(f"Group deleted: {group_id}")
        return JsonResponse({
            "message": "Group deleted successfully",
            "group_id": group_id
        })
        
    except Exception as e:
        logger.error(f"Error in delete_group: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def list_groups(request):
    """List groups - converted from Lambda list_groups function"""
    try:
        parent_id = request.GET.get('parent_id')
        
        # TODO: migrate to Django ORM or RDS model
        # if parent_id:
        #     groups = Group.objects.filter(parent_id=parent_id)
        # else:
        #     groups = Group.objects.filter(parent_id__isnull=True)
        # return JsonResponse(list(groups.values()), safe=False)
        
        return JsonResponse([])  # Placeholder
        
    except Exception as e:
        logger.error(f"Error in list_groups: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def create_stock(request):
    """Create stock item - converted from Lambda create_stock function"""
    try:
        body = json.loads(request.body)
        
        required = ['name', 'quantity', 'defective', 'cost_per_unit', 'stock_limit', 'username', 'unit', 'group_id']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Check if item already exists
        # if Stock.objects.filter(item_id=body['name']).exists():
        #     return JsonResponse({"message": "already exist"}, status=400)

        item_id = body['name']
        quantity = Decimal(str(body['quantity']))
        defective = Decimal(str(body['defective']))
        cost_per_unit = Decimal(str(body['cost_per_unit']))
        stock_limit = Decimal(str(body['stock_limit']))
        username = body['username']
        unit = body['unit']
        group_id = body['group_id']

        available_qty = quantity - defective
        total_cost = available_qty * cost_per_unit

        # TODO: migrate to Django ORM or RDS model
        # Stock.objects.create(
        #     item_id=item_id,
        #     name=item_id,
        #     quantity=int(available_qty),
        #     cost_per_unit=cost_per_unit,
        #     total_cost=total_cost,
        #     stock_limit=stock_limit,
        #     defective=int(defective),
        #     total_quantity=int(quantity),
        #     unit=unit,
        #     username=username,
        #     group_id=group_id
        # )

        logger.info(f"Stock created: {item_id}")
        
        return JsonResponse({
            "message": "Stock created successfully.",
            "item_id": item_id,
            "quantity": int(available_qty),
            "total_quantity": int(quantity),
            "cost_per_unit": float(cost_per_unit),
            "total_cost": float(total_cost),
            "stock_limit": float(stock_limit),
            "defective": int(defective),
            "unit": unit,
            "group_id": group_id
        })
        
    except Exception as e:
        logger.error(f"Error in create_stock: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def update_stock(request):
    """Update stock item - converted from Lambda update_stock function"""
    try:
        body = json.loads(request.body)
        
        item_id = body.get('name')
        if not item_id:
            return JsonResponse({"error": "'name' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # stock_item = Stock.objects.filter(item_id=item_id).first()
        # if not stock_item:
        #     return JsonResponse({"error": "Stock item not found"}, status=404)

        # Handle defective-only update
        keys = set(body.keys()) - {'operation'}
        if keys == {'name', 'defective', 'username'}:
            # TODO: Update only defective count
            pass

        # Handle full update
        required = ['name', 'quantity', 'defective', 'cost_per_unit', 'stock_limit', 'unit', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: Implement full stock update logic
        
        logger.info(f"Stock updated: {item_id}")
        return JsonResponse({"message": "Stock updated successfully."})
        
    except Exception as e:
        logger.error(f"Error in update_stock: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def delete_stock(request):
    """Delete stock item - converted from Lambda delete_stock function"""
    try:
        body = json.loads(request.body)
        
        required = ['name', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        name = body['name']
        username = body['username']

        # TODO: migrate to Django ORM or RDS model
        # stock_item = Stock.objects.filter(item_id=name).first()
        # if not stock_item:
        #     return JsonResponse({"error": f"Stock item '{name}' not found."}, status=404)
        # stock_item.delete()

        logger.info(f"Stock '{name}' deleted by {username}.")
        return JsonResponse({"message": f"Stock '{name}' deleted successfully."})
        
    except Exception as e:
        logger.error(f"Error in delete_stock: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_all_stocks(request):
    """Get all stocks with group hierarchy - converted from Lambda get_all_stocks function"""
    try:
        # TODO: migrate to Django ORM or RDS model
        # Implement nested group structure logic
        return JsonResponse([])  # Placeholder
        
    except Exception as e:
        logger.error(f"Error in get_all_stocks: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def list_inventory_stock(request):
    """List inventory stock - converted from Lambda list_inventory_stock function"""
    try:
        # TODO: migrate to Django ORM or RDS model
        # stocks = Stock.objects.all()
        # return JsonResponse(list(stocks.values()), safe=False)
        
        return JsonResponse([])  # Placeholder
        
    except Exception as e:
        logger.error(f"Error in list_inventory_stock: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def add_stock_quantity(request):
    """Add stock quantity - converted from Lambda add_stock_quantity function"""
    try:
        body = json.loads(request.body)
        
        for field in ("name", "quantity_to_add", "username"):
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement stock quantity addition logic
        
        return JsonResponse({"message": "Stock quantity added successfully."})
        
    except Exception as e:
        logger.error(f"Error in add_stock_quantity: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def subtract_stock_quantity(request):
    """Subtract stock quantity - converted from Lambda subtract_stock_quantity function"""
    try:
        body = json.loads(request.body)
        
        for field in ("name", "quantity_to_subtract", "username"):
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement stock quantity subtraction logic
        
        return JsonResponse({"message": "Stock quantity subtracted successfully."})
        
    except Exception as e:
        logger.error(f"Error in subtract_stock_quantity: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def add_defective_goods(request):
    """Add defective goods - converted from Lambda add_defective_goods function"""
    try:
        body = json.loads(request.body)
        
        required = ['name', 'defective_to_add', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement defective goods addition logic
        
        return JsonResponse({"message": "Defective goods added successfully."})
        
    except Exception as e:
        logger.error(f"Error in add_defective_goods: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def subtract_defective_goods(request):
    """Subtract defective goods - converted from Lambda subtract_defective_goods function"""
    try:
        body = json.loads(request.body)
        
        required = ['name', 'defective_to_subtract', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement defective goods subtraction logic
        
        return JsonResponse({"message": "Defective goods subtracted successfully."})
        
    except Exception as e:
        logger.error(f"Error in subtract_defective_goods: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def create_product(request):
    """Create production product - converted from Lambda create_product function"""
    try:
        body = json.loads(request.body)
        
        required = ['product_name', 'stock_needed', 'username', 'wastage_percent', 'transport_cost', 'labour_cost', 'other_cost']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement product creation with cost calculations
        
        product_id = str(uuid.uuid4())
        logger.info(f"Product created: {product_id}")
        
        return JsonResponse({
            "message": "Product created successfully",
            "product_id": product_id
        })
        
    except Exception as e:
        logger.error(f"Error in create_product: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def update_product(request):
    """Update product - converted from Lambda update_product function"""
    try:
        body = json.loads(request.body)
        
        if 'product_id' not in body or 'username' not in body:
            return JsonResponse({"error": "'product_id' and 'username' are required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement product update logic
        
        return JsonResponse({"message": "Product updated successfully"})
        
    except Exception as e:
        logger.error(f"Error in update_product: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def update_product_details(request):
    """Update product details - converted from Lambda update_product_details function"""
    try:
        body = json.loads(request.body)
        
        missing = [f for f in ("product_id", "username") if f not in body]
        if missing:
            return JsonResponse({"error": f"Missing required field(s): {', '.join(missing)}"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Update only cost-related fields: wastage_percent, transport_cost, labour_cost, other_cost
        # Then recalculate all derived fields
        
        return JsonResponse({"message": "Product details updated successfully"})
        
    except Exception as e:
        logger.error(f"Error in update_product_details: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def delete_product(request):
    """Delete product - converted from Lambda delete_product function"""
    try:
        body = json.loads(request.body)
        
        required = ['product_id', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # product = Product.objects.filter(product_id=body['product_id']).first()
        # if not product:
        #     return JsonResponse({"error": "Product not found"}, status=404)
        # product.delete()
        
        return JsonResponse({"message": "Product deleted successfully"})
        
    except Exception as e:
        logger.error(f"Error in delete_product: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_all_products(request):
    """Get all products - converted from Lambda get_all_products function"""
    try:
        # TODO: migrate to Django ORM or RDS model
        # products = Product.objects.all()
        # return JsonResponse(list(products.values()), safe=False)
        
        return JsonResponse([])  # Placeholder
        
    except Exception as e:
        logger.error(f"Error in get_all_products: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def alter_product_components(request):
    """Alter product components - converted from Lambda alter_product_components function"""
    try:
        body = json.loads(request.body)
        
        missing = [f for f in ("product_id", "username") if f not in body]
        if missing:
            return JsonResponse({"error": f"Missing required field(s): {', '.join(missing)}"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement product component alteration logic
        
        return JsonResponse({"message": "Product components altered successfully"})
        
    except Exception as e:
        logger.error(f"Error in alter_product_components: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def push_to_production(request):
    """Push product to production - converted from Lambda push_to_production function"""
    try:
        body = json.loads(request.body)
        
        required = ['product_id', 'quantity', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement production push logic with stock deductions
        
        push_id = str(uuid.uuid4())
        logger.info(f"Pushed to production: {push_id}")
        
        return JsonResponse({
            "message": "Product pushed to production successfully.",
            "push_id": push_id
        })
        
    except Exception as e:
        logger.error(f"Error in push_to_production: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def undo_production(request):
    """Undo production - converted from Lambda undo_production function"""
    try:
        body = json.loads(request.body)
        
        required = ['push_id', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement production undo logic
        
        return JsonResponse({"message": "Production undone successfully"})
        
    except Exception as e:
        logger.error(f"Error in undo_production: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def delete_push_to_production(request):
    """Delete push to production - converted from Lambda delete_push_to_production function"""
    try:
        body = json.loads(request.body)
        
        required = ['push_id', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # push = PushToProduction.objects.filter(push_id=body['push_id']).first()
        # if not push:
        #     return JsonResponse({"error": "Push record not found"}, status=404)
        # push.delete()
        
        return JsonResponse({"message": "Push record deleted successfully"})
        
    except Exception as e:
        logger.error(f"Error in delete_push_to_production: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def undo_action(request):
    """Undo last action - converted from Lambda undo_action function"""
    try:
        body = json.loads(request.body)
        
        username = body.get('username')
        if not username:
            return JsonResponse({"error": "'username' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement undo logic based on operation type
        
        return JsonResponse({"message": "Action undone successfully."})
        
    except Exception as e:
        logger.error(f"Error in undo_action: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def create_description(request):
    """Create stock description - converted from Lambda create_description function"""
    try:
        body = json.loads(request.body)
        
        for field in ('stock', 'description', 'username'):
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # StockRemarks.objects.create(
        #     stock=body['stock'],
        #     description=body['description'],
        #     username=body['username'],
        #     created_at=timezone.now()
        # )
        
        return JsonResponse({"message": "Description saved successfully."})
        
    except Exception as e:
        logger.error(f"Error in create_description: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def get_description(request):
    """Get stock description - converted from Lambda get_description function"""
    try:
        body = json.loads(request.body)
        
        if 'stock' not in body:
            return JsonResponse({"error": "'stock' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # description = StockRemarks.objects.filter(stock=body['stock']).first()
        # if not description:
        #     return JsonResponse({"error": "No description found"}, status=404)
        
        return JsonResponse({
            "stock": body['stock'],
            "description": "Sample description",
            "username": "sample_user",
            "created_at": "2024-01-01T00:00:00"
        })
        
    except Exception as e:
        logger.error(f"Error in get_description: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_all_descriptions(request):
    """Get all descriptions - converted from Lambda get_all_descriptions function"""
    try:
        # TODO: migrate to Django ORM or RDS model
        # descriptions = StockRemarks.objects.all()
        # return JsonResponse(list(descriptions.values()), safe=False)
        
        return JsonResponse([])  # Placeholder
        
    except Exception as e:
        logger.error(f"Error in get_all_descriptions: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def save_opening_stock(request):
    """Save opening stock - converted from Lambda save_opening_stock function"""
    try:
        body = json.loads(request.body)
        
        if 'username' not in body:
            return JsonResponse({"error": "'username' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement opening stock save logic
        
        return JsonResponse({"message": "Opening stock saved successfully."})
        
    except Exception as e:
        logger.error(f"Error in save_opening_stock: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def save_closing_stock(request):
    """Save closing stock - converted from Lambda save_closing_stock function"""
    try:
        body = json.loads(request.body)
        
        if 'username' not in body:
            return JsonResponse({"error": "'username' is required"}, status=400)

        # TODO: migrate to Django ORM or RDS model
        # Implement closing stock save logic
        
        return JsonResponse({"message": "Closing stock saved successfully."})
        
    except Exception as e:
        logger.error(f"Error in save_closing_stock: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def delete_transaction_data(request):
    """Delete transaction data - converted from Lambda delete_transaction_data function"""
    try:
        body = json.loads(request.body)
        
        # Admin auth check
        if not (body.get('username') == 'admin' and body.get('password') == '37773'):
            return JsonResponse({"error": "Unauthorized: Admin credentials required."}, status=403)

        # TODO: migrate to Django ORM or RDS model
        # StockTransaction.objects.all().delete()
        
        return JsonResponse({"message": "All transaction data deleted."})
        
    except Exception as e:
        logger.error(f"Error in delete_transaction_data: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)