"""
URL configuration for backend project.
"""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

@csrf_exempt
def lambda_handler_view(request):
    """Main router that mimics the lambda_handler function"""
    if request.method == "OPTIONS":
        response = JsonResponse({})
        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "POST, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type"
        return response
    
    try:
        body = json.loads(request.body)
        operation = body.get('operation')
        
        if not operation:
            return JsonResponse({"error": "Missing 'operation' field"}, status=400)
        
        # Route to appropriate app based on operation
        if operation in ['CreateGroup', 'ListGroups', 'DeleteGroup', 'AdminViewUsers', 'AdminUpdateUser', 'RegisterUser', 'LoginUser']:
            from users import views as users_views
            return getattr(users_views, operation.lower().replace('admin', 'admin_'))(request, body)
            
        elif operation in ['CreateStock', 'UpdateStock', 'DeleteStock', 'AddStockQuantity', 'SubtractStockQuantity', 'AddDefectiveGoods', 'SubtractDefectiveGoods', 'GetAllStocks', 'ListInventoryStock', 'CreateDescription', 'GetDescription', 'GetAllDescriptions', 'SaveOpeningStock', 'SaveClosingStock']:
            from stock import views as stock_views
            return getattr(stock_views, operation.lower().replace('get', 'get_').replace('list', 'list_').replace('save', 'save_').replace('create', 'create_').replace('add', 'add_').replace('subtract', 'subtract_'))(request, body)
            
        elif operation in ['CreateProduct', 'UpdateProduct', 'DeleteProduct', 'GetAllProducts', 'PushToProduction', 'UndoProduction', 'DeletePushToProduction', 'GetDailyPushToProduction', 'GetWeeklyPushToProduction', 'GetMonthlyPushToProduction']:
            from production import views as production_views
            return getattr(production_views, operation.lower().replace('get', 'get_').replace('push', 'push_').replace('undo', 'undo_').replace('delete', 'delete_'))(request, body)
            
        elif operation in ['GetDailyReport', 'GetWeeklyReport', 'GetMonthlyReport', 'GetAllStockTransactions', 'GetDailyConsumptionSummary', 'GetWeeklyConsumptionSummary', 'GetMonthlyConsumptionSummary', 'GetDailyInward', 'GetWeeklyInward', 'GetMonthlyInward', 'GetTodayLogs', 'GetItemHistory']:
            from reports import views as reports_views
            return getattr(reports_views, operation.lower().replace('get', 'get_'))(request, body)
            
        elif operation in ['UndoAction', 'DeleteTransactionData']:
            from undo import views as undo_views
            return getattr(undo_views, operation.lower().replace('delete', 'delete_'))(request, body)
            
        else:
            return JsonResponse({"error": "Invalid operation"}, status=400)
        
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON format"}, status=400)
    except Exception as e:
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', lambda_handler_view, name='lambda_handler'),
    path('api/users/', include('users.urls')),
    path('api/stock/', include('stock.urls')),
    path('api/production/', include('production.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/undo/', include('undo.urls')),
]