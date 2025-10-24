import json
import uuid
from decimal import Decimal
from datetime import datetime, timedelta
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from .models import Product, PushToProduction
from .services import recalc_max_produce, recalc_all_production, get_group_chain
from stock.models import Stock
from undo.services import log_transaction, log_undo_action
import logging

logger = logging.getLogger(__name__)

class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, Decimal):
            return float(o)
        return super(DecimalEncoder, self).default(o)

@csrf_exempt
def create_product(request, body):
    try:
        required = ['product_name', 'stock_needed', 'username', 'wastage_percent', 'transport_cost', 'labour_cost', 'other_cost']
        for f in required:
            if f not in body:
                return JsonResponse({"error": f"'{f}' is required"}, status=400)

        username = body['username']
        product_name = body['product_name']
        stock_needed = {k: Decimal(str(v)) for k, v in body['stock_needed'].items()}
        wastage_pct = Decimal(str(body['wastage_percent']))
        transport_cost = Decimal(str(body['transport_cost']))
        labour_cost = Decimal(str(body['labour_cost']))
        other_cost = Decimal(str(body['other_cost']))

        base_cost = Decimal('0')
        max_produce = None
        cost_bd = {}
        
        for item_id, qty_needed in stock_needed.items():
            try:
                stock_item = Stock.objects.get(item_id=item_id)
                avail = Decimal(str(stock_item.quantity))
                possible = avail // qty_needed
                max_produce = possible if max_produce is None else min(max_produce, possible)
                cpu = Decimal(str(stock_item.cost_per_unit))
                c_item = cpu * qty_needed
                cost_bd[item_id] = c_item
                base_cost += c_item
            except Stock.DoesNotExist:
                max_produce = Decimal('0')
                base_cost = Decimal('0')
                cost_bd = {}
                break
                
        if max_produce is None:
            max_produce = Decimal('0')

        wastage_amt = (base_cost * wastage_pct) / Decimal('100')
        total_cost = base_cost + wastage_amt + transport_cost + labour_cost + other_cost

        product_id = str(uuid.uuid4())
        product = Product.objects.create(
            product_id=product_id,
            product_name=product_name,
            stock_needed={k: str(v) for k, v in stock_needed.items()},
            max_produce=int(max_produce),
            original_max_produce=int(max_produce),
            username=username,
            production_cost_breakdown={k: str(v) for k, v in cost_bd.items()},
            production_cost_total=base_cost,
            wastage_percent=wastage_pct,
            wastage_amount=wastage_amt,
            transport_cost=transport_cost,
            labour_cost=labour_cost,
            other_cost=other_cost,
            total_cost=total_cost,
            inventory=int(max_produce)
        )

        log_transaction("CreateProduct", {
            "product_id": product_id,
            "base_cost": base_cost,
            "wastage_pct": wastage_pct,
            "wastage_amt": wastage_amt,
            "transport_cost": transport_cost,
            "labour_cost": labour_cost,
            "other_cost": other_cost,
            "total_cost": total_cost
        }, username)
        log_undo_action("CreateProduct", {"product_id": product_id}, username)

        return JsonResponse({
            "message": "Product created successfully",
            "product_id": product_id,
            "production_cost_total": float(base_cost),
            "wastage_percent": float(wastage_pct),
            "wastage_amount": float(wastage_amt),
            "transport_cost": float(transport_cost),
            "labour_cost": float(labour_cost),
            "other_cost": float(other_cost),
            "total_cost": float(total_cost)
        }, encoder=DecimalEncoder)

    except Exception as e:
        logger.error(f"Error in create_product: {e}")
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def alter_product_components(request, body):
    try:
        missing = [f for f in ("product_id", "username") if f not in body]
        if missing:
            return JsonResponse({
                "error": f"Missing required field(s): {', '.join(missing)}"
            }, status=400)

        product_id = body["product_id"]
        username = body["username"]
        to_delete = body.get("stock_delete", [])
        to_add_map = body.get("stock_add", {})

        try:
            product = Product.objects.get(product_id=product_id)
        except Product.DoesNotExist:
            return JsonResponse({
                "error": f"Product '{product_id}' not found."
            }, status=404)

        # Check if materials exist in stock table
        for mat_id in to_add_map:
            try:
                Stock.objects.get(item_id=mat_id)
            except Stock.DoesNotExist:
                return JsonResponse({
                    "error": f"Cannot add '{mat_id}': not found in stock table."
                }, status=400)

        # Parse existing stock_needed
        raw_stock_map = product.stock_needed or {}
        current_map = {}
        for mat_id, qty_val in raw_stock_map.items():
            try:
                current_map[mat_id] = float(qty_val)
            except (ValueError, TypeError):
                try:
                    current_map[mat_id] = float(Decimal(str(qty_val)))
                except:
                    current_map[mat_id] = 0.0

        original_map = current_map.copy()

        # Delete materials
        for mat_id in to_delete:
            current_map.pop(mat_id, None)

        # Add/update materials
        for mat_id, qty in to_add_map.items():
            try:
                q = float(qty)
                if q <= 0:
                    raise ValueError()
                current_map[mat_id] = q
            except:
                return JsonResponse({
                    "error": f"Invalid quantity for '{mat_id}': must be a positive number."
                }, status=400)

        # Filter out ≤0
        current_map = {k: v for k, v in current_map.items() if v > 0}

        # If no change, return early
        if current_map == original_map:
            return JsonResponse({"message": "No changes to apply."})

        def to_float(x):
            try:
                return float(x)
            except:
                try:
                    return float(Decimal(str(x)))
                except:
                    return 0.0

        update_body = {
            "operation": "UpdateProduct",
            "product_id": product_id,
            "username": username,
            "stock_needed": current_map,
            "wastage_percent": to_float(product.wastage_percent),
            "transport_cost": to_float(product.transport_cost),
            "labour_cost": to_float(product.labour_cost),
            "other_cost": to_float(product.other_cost),
        }

        response = update_product(request, update_body)

        change_log = {
            "product_id": product_id,
            "stock_delete": to_delete,
            "stock_add": to_add_map
        }
        log_transaction("AlterProductComponents", change_log, username)
        log_undo_action("AlterProductComponents", change_log, username)

        return response

    except Exception as e:
        return JsonResponse({
            "error": "Internal server error",
            "message": str(e)
        }, status=500)

@csrf_exempt
def update_product_details(request, body):
    try:
        missing = [f for f in ("product_id", "username") if f not in body]
        if missing:
            return JsonResponse({
                "error": f"Missing required field(s): {', '.join(missing)}"
            }, status=400)

        product_id = body["product_id"]
        username = body["username"]

        try:
            product = Product.objects.get(product_id=product_id)
        except Product.DoesNotExist:
            return JsonResponse({"error": "Product not found."}, status=404)

        # Collect only the four allowed fields
        updatables = {}
        for field in ("wastage_percent", "transport_cost", "labour_cost", "other_cost"):
            if field in body:
                try:
                    updatables[field] = Decimal(str(body[field]))
                except:
                    return JsonResponse({
                        "error": f"Invalid value for '{field}'"
                    }, status=400)

        if not updatables:
            return JsonResponse({
                "error": "You must provide at least one of wastage_percent, transport_cost, labour_cost, other_cost"
            }, status=400)

        # Update the fields
        old_values = {}
        for field, value in updatables.items():
            old_values[field] = str(getattr(product, field))
            setattr(product, field, value)
        product.save()

        log_transaction("UpdateProductDetails", {
            "product_id": product_id,
            **{k: float(v) for k, v in updatables.items()}
        }, username)
        log_undo_action("UpdateProductDetails", {
            "product_id": product_id,
            "old_values": old_values
        }, username)

        # Immediately recalc all derived fields
        update_product(request, {
            "operation": "UpdateProduct",
            "product_id": product_id,
            "username": username
        })

        return JsonResponse({
            "message": "Product cost details updated.",
            "product_id": product_id,
            **{k: float(v) for k, v in updatables.items()},
            "updated_at": product.updated_at.isoformat()
        }, encoder=DecimalEncoder)

    except Exception as e:
        logger.error(f"Error in update_product_details: {e}")
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def get_monthly_production_summary(request, body):
    try:
        now = datetime.utcnow() + timedelta(hours=5, minutes=30)
        month_prefix = now.strftime("%Y-%m")

        pushes = PushToProduction.objects.filter(timestamp__startswith=month_prefix)

        summary = {}
        for p in pushes:
            pid = p.product_id
            name = p.product_name
            qty = Decimal(str(p.quantity_produced))
            if pid in summary:
                summary[pid]["total_quantity"] += qty
            else:
                summary[pid] = {
                    "product_id": pid,
                    "product_name": name,
                    "total_quantity": qty
                }

        items = []
        grand = Decimal("0")
        for v in summary.values():
            items.append({
                "product_id": v["product_id"],
                "product_name": v["product_name"],
                "total_quantity": float(v["total_quantity"])
            })
            grand += v["total_quantity"]

        return JsonResponse({
            "month": month_prefix,
            "items": items,
            "total": float(grand)
        })

    except Exception as e:
        logger.error(f"Error in get_monthly_production_summary: {e}")
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def update_product(request, body):
    try:
        if 'product_id' not in body or 'username' not in body:
            return JsonResponse({'error': "'product_id' and 'username' are required"}, status=400)
            
        product_id = body['product_id']
        username = body['username']
        
        try:
            product = Product.objects.get(product_id=product_id)
        except Product.DoesNotExist:
            return JsonResponse({'error': 'Product not found'}, status=404)

        raw_sn = body.get('stock_needed', product.stock_needed)
        stock_needed = {k: Decimal(str(v)) for k, v in raw_sn.items()}

        wastage_pct = Decimal(str(body.get('wastage_percent', product.wastage_percent)))
        transport_cost = Decimal(str(body.get('transport_cost', product.transport_cost)))
        labour_cost = Decimal(str(body.get('labour_cost', product.labour_cost)))
        other_cost = Decimal(str(body.get('other_cost', product.other_cost)))

        base_cost = Decimal('0')
        max_prod = None
        cost_break = {}

        for item_id, qty_needed in stock_needed.items():
            try:
                stock_item = Stock.objects.get(item_id=item_id)
                available = Decimal(str(stock_item.quantity))
                possible = available // qty_needed if qty_needed > 0 else Decimal('0')
                max_prod = possible if max_prod is None else min(max_prod, possible)
                cpu = Decimal(str(stock_item.cost_per_unit))
                ci = cpu * qty_needed
                cost_break[item_id] = ci
                base_cost += ci
            except Stock.DoesNotExist:
                max_prod = Decimal('0')
                base_cost = Decimal('0')
                cost_break = {}
                break

        if max_prod is None:
            max_prod = Decimal('0')

        wastage_amt = (base_cost * wastage_pct) / Decimal('100')
        total_cost = base_cost + wastage_amt + transport_cost + labour_cost + other_cost

        product.stock_needed = stock_needed
        product.wastage_percent = wastage_pct
        product.transport_cost = transport_cost
        product.labour_cost = labour_cost
        product.other_cost = other_cost
        product.max_produce = max_prod
        product.production_cost_breakdown = cost_break
        product.production_cost_total = base_cost
        product.wastage_amount = wastage_amt
        product.total_cost = total_cost
        product.inventory = max_prod
        product.save()

        log_transaction("UpdateProduct", {
            'product_id': product_id,
            'production_cost_total': total_cost,
            'wastage_amount': wastage_amt,
            'total_cost': total_cost
        }, username)
        log_undo_action("UpdateProduct", {
            'product_id': product_id,
            'old_state': {
                'product_name': product.product_name,
                'stock_needed': product.stock_needed
            }
        }, username)

        return JsonResponse({
            'message': 'Product updated successfully',
            'product_id': product_id,
            'total_cost': total_cost,
            'max_produce': max_prod
        }, encoder=DecimalEncoder)

    except Exception as e:
        logger.error(f"Error in update_product: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def delete_product(request, body):
    try:
        required = ['product_id', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)
                
        product_id = body['product_id']
        username = body['username']
        
        try:
            product = Product.objects.get(product_id=product_id)
            deleted_product = {
                'product_id': product.product_id,
                'product_name': product.product_name,
                'stock_needed': product.stock_needed
            }
            product.delete()
        except Product.DoesNotExist:
            return JsonResponse({"error": f"Product '{product_id}' not found."}, status=404)

        log_transaction("DeleteProduct", {"product_id": product_id, "details": f"Product '{product_id}' deleted"}, username)
        log_undo_action("DeleteProduct", {"deleted_product": deleted_product}, username)
        
        logger.info(f"Product '{product_id}' deleted by {username}.")
        return JsonResponse({"message": f"Product '{product_id}' deleted successfully."})
        
    except Exception as e:
        logger.error(f"Error in delete_product: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
def get_all_products(request, body):
    try:
        products = Product.objects.all()
        enriched = []
        
        for p in products:
            details = []
            for mat_id, qty_str in p.stock_needed.items():
                try:
                    qty = float(qty_str)
                except:
                    qty = float(Decimal(str(qty_str)))
                    
                try:
                    stock_item = Stock.objects.get(item_id=mat_id)
                    group_id = stock_item.group_id
                    chain = get_group_chain(group_id) if group_id else []
                except Stock.DoesNotExist:
                    chain = []
                    
                details.append({
                    'item_id': mat_id,
                    'required_qty': qty,
                    'group_chain': chain
                })
            
            product_data = {
                'product_id': p.product_id,
                'product_name': p.product_name,
                'max_produce': p.max_produce,
                'original_max_produce': p.original_max_produce,
                'username': p.username,
                'production_cost_breakdown': p.production_cost_breakdown,
                'production_cost_total': p.production_cost_total,
                'wastage_percent': p.wastage_percent,
                'wastage_amount': p.wastage_amount,
                'transport_cost': p.transport_cost,
                'labour_cost': p.labour_cost,
                'other_cost': p.other_cost,
                'total_cost': p.total_cost,
                'inventory': p.inventory,
                'created_at': p.created_at.isoformat(),
                'stock_details': details
            }
            enriched.append(product_data)

        return JsonResponse(enriched, safe=False, encoder=DecimalEncoder)

    except Exception as e:
        logger.error(f"Error in get_all_products: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def push_to_production(request, body):
    try:
        required = ['product_id', 'quantity', 'username']
        for f in required:
            if f not in body:
                return JsonResponse({"error": f"'{f}' is required"}, status=400)

        product_id = body['product_id']
        quantity_to_produce = Decimal(str(body['quantity']))
        username = body['username']

        if quantity_to_produce <= 0:
            return JsonResponse({"error": "quantity must be > 0"}, status=400)

        try:
            product = Product.objects.get(product_id=product_id)
        except Product.DoesNotExist:
            return JsonResponse({"error": f"Product '{product_id}' not found."}, status=404)

        product_name = product.product_name
        stock_needed = product.stock_needed or {}

        if not stock_needed:
            return JsonResponse({"error": "Product has no 'stock_needed' defined."}, status=400)

        required_deductions = {}
        cost_per_unit_total = Decimal('0')

        for item_id, qty_each in stock_needed.items():
            qty_each_dec = Decimal(str(qty_each))
            total_needed = qty_each_dec * quantity_to_produce

            try:
                stock_item = Stock.objects.get(item_id=item_id)
                available = Decimal(str(stock_item.quantity))
                cpu = Decimal(str(stock_item.cost_per_unit))
                
                if available < total_needed:
                    return JsonResponse({
                        "error": f"Insufficient stock '{item_id}' to produce {float(quantity_to_produce)}.",
                        "available": float(available),
                        "required": float(total_needed)
                    }, status=400)
                    
                required_deductions[item_id] = total_needed
                cost_per_unit_total += (cpu * qty_each_dec)
            except Stock.DoesNotExist:
                return JsonResponse({"error": f"Required stock '{item_id}' not found."}, status=400)

        with transaction.atomic():
            for item_id, deduct_qty in required_deductions.items():
                stock_item = Stock.objects.get(item_id=item_id)
                new_available = Decimal(str(stock_item.quantity)) - deduct_qty
                new_total = new_available + Decimal(str(stock_item.defective))
                cpu = Decimal(str(stock_item.cost_per_unit))
                new_total_cost = Decimal(str(stock_item.total_cost)) - (cpu * deduct_qty)
                if new_total_cost < 0:
                    new_total_cost = Decimal('0')

                stock_item.quantity = new_available
                stock_item.total_quantity = new_total
                stock_item.total_cost = new_total_cost
                stock_item.save()

            push_id = str(uuid.uuid4())
            total_production_cost = cost_per_unit_total * quantity_to_produce

            PushToProduction.objects.create(
                push_id=push_id,
                product_id=product_id,
                product_name=product_name,
                quantity_produced=quantity_to_produce,
                stock_deductions={iid: float(qty) for iid, qty in required_deductions.items()},
                status='ACTIVE',
                username=username,
                production_cost_per_unit=cost_per_unit_total,
                total_production_cost=total_production_cost
            )

            log_transaction("PushToProduction", {
                "push_id": push_id,
                "product_id": product_id,
                "product_name": product_name,
                "quantity_produced": float(quantity_to_produce),
                "deductions": {iid: float(qty) for iid, qty in required_deductions.items()},
                "production_cost_per_unit": float(cost_per_unit_total),
                "total_production_cost": float(total_production_cost)
            }, username)

            log_undo_action("PushToProduction", {"push_id": push_id}, username)
            recalc_max_produce(product_id)

            logger.info(f"Pushed {quantity_to_produce} of '{product_name}' to production (push_id={push_id}).")

            return JsonResponse({
                "message": "Product pushed to production successfully.",
                "push_id": push_id,
                "product_id": product_id,
                "product_name": product_name,
                "quantity_produced": float(quantity_to_produce),
                "production_cost_per_unit": float(cost_per_unit_total),
                "total_production_cost": float(total_production_cost),
                "stock_deductions": {iid: float(qty) for iid, qty in required_deductions.items()}
            })

    except Exception as e:
        logger.error(f"Error in push_to_production: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
def undo_production(request, body):
    try:
        required = ['push_id', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)
                
        push_id = body['push_id']
        username = body['username']
        
        try:
            push_item = PushToProduction.objects.get(push_id=push_id)
        except PushToProduction.DoesNotExist:
            return JsonResponse({"error": f"Push '{push_id}' not found."}, status=404)
            
        if push_item.status != 'ACTIVE':
            return JsonResponse({"error": f"Push '{push_id}' is not active or already undone."}, status=400)

        product_id = push_item.product_id
        stock_deductions = push_item.stock_deductions

        with transaction.atomic():
            for item_id, deduction in stock_deductions.items():
                try:
                    stock_item = Stock.objects.get(item_id=item_id)
                    current_qty = Decimal(str(stock_item.quantity))
                    new_qty = current_qty + Decimal(str(deduction))
                    stock_item.quantity = new_qty
                    stock_item.save()
                except Stock.DoesNotExist:
                    continue

            push_item.status = 'UNDONE'
            push_item.save()

        log_transaction("UndoProduction", {"push_id": push_id, "details": f"Stock restored for push '{push_id}'"}, username)
        recalc_max_produce(product_id)
        
        logger.info(f"Undo push '{push_id}' by {username}, stock restored.")
        return JsonResponse({"message": f"Push '{push_id}' undone successfully."})
        
    except Exception as e:
        logger.error(f"Error in undo_production: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
def delete_push_to_production(request, body):
    try:
        required = ['push_id', 'username']
        for field in required:
            if field not in body:
                return JsonResponse({"error": f"'{field}' is required"}, status=400)
                
        push_id = body['push_id']
        username = body['username']
        
        try:
            push_item = PushToProduction.objects.get(push_id=push_id)
            push_item.delete()
        except PushToProduction.DoesNotExist:
            return JsonResponse({"error": f"Push record '{push_id}' not found."}, status=404)

        log_transaction("DeletePushToProduction", {"push_id": push_id, "details": f"Push record '{push_id}' deleted"}, username)
        
        logger.info(f"Push record '{push_id}' deleted by {username}.")
        return JsonResponse({"message": f"Push record '{push_id}' deleted successfully."})
        
    except Exception as e:
        logger.error(f"Error in delete_push_to_production: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
def get_daily_push_to_production(request, body):
    try:
        username = body.get('username', 'Unknown')
        date_str = body.get('date')
        if not date_str:
            return JsonResponse({"error": "'date' is required (format: YYYY-MM-DD)"}, status=400)

        items = PushToProduction.objects.filter(timestamp__date=date_str)
        
        from collections import defaultdict
        product_summary = defaultdict(lambda: {"product_name": "", "total_quantity": 0})

        daily_items = []
        for item in items:
            item_data = {
                'push_id': item.push_id,
                'product_id': item.product_id,
                'product_name': item.product_name,
                'quantity_produced': item.quantity_produced,
                'stock_deductions': item.stock_deductions,
                'status': item.status,
                'username': item.username,
                'production_cost_per_unit': item.production_cost_per_unit,
                'total_production_cost': item.total_production_cost,
                'timestamp': item.timestamp.isoformat()
            }
            daily_items.append(item_data)
            
            product_id = item.product_id
            product_name = item.product_name
            quantity = float(item.quantity_produced)

            product_summary[product_id]["product_name"] = product_name
            product_summary[product_id]["total_quantity"] += quantity

        summary_list = []
        for product_id, data in product_summary.items():
            summary_list.append({
                "product_id": product_id,
                "product_name": data["product_name"],
                "total_quantity": data["total_quantity"]
            })

        result = {
            "summary": summary_list,
            "items": daily_items
        }

        logger.info(f"User '{username}' retrieved daily push-to-production records for {date_str}")
        return JsonResponse(result, encoder=DecimalEncoder)

    except Exception as e:
        logger.error(f"Error in get_daily_push_to_production: {e}")
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def get_weekly_push_to_production(request, body):
    try:
        username = body.get('username', 'Unknown')
        from_str = body.get('from_date')
        to_str = body.get('to_date')
        if not from_str or not to_str:
            return JsonResponse({
                "error": "'from_date' and 'to_date' are required (format: YYYY-MM-DD)"
            }, status=400)

        items = PushToProduction.objects.filter(timestamp__date__range=[from_str, to_str])
        
        from collections import defaultdict
        product_summary = defaultdict(lambda: {"product_name": "", "total_quantity": 0})

        weekly_items = []
        for item in items:
            item_data = {
                'push_id': item.push_id,
                'product_id': item.product_id,
                'product_name': item.product_name,
                'quantity_produced': item.quantity_produced,
                'stock_deductions': item.stock_deductions,
                'status': item.status,
                'username': item.username,
                'production_cost_per_unit': item.production_cost_per_unit,
                'total_production_cost': item.total_production_cost,
                'timestamp': item.timestamp.isoformat()
            }
            weekly_items.append(item_data)
            
            product_id = item.product_id
            product_name = item.product_name
            quantity = float(item.quantity_produced)

            product_summary[product_id]["product_name"] = product_name
            product_summary[product_id]["total_quantity"] += quantity

        summary_list = []
        for product_id, data in product_summary.items():
            summary_list.append({
                "product_id": product_id,
                "product_name": data["product_name"],
                "total_quantity": data["total_quantity"]
            })

        result = {
            "summary": summary_list,
            "items": weekly_items
        }

        logger.info(f"User '{username}' retrieved weekly push-to-production records from {from_str} to {to_str}")
        return JsonResponse(result, encoder=DecimalEncoder)

    except Exception as e:
        logger.error(f"Error in get_weekly_push_to_production: {e}")
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def get_monthly_push_to_production(request, body):
    try:
        username = body.get('username', 'Unknown')
        from_str = body.get('from_date')
        to_str = body.get('to_date')
        if not from_str or not to_str:
            return JsonResponse({
                "error": "'from_date' and 'to_date' are required (format: YYYY-MM-DD)"
            }, status=400)

        items = PushToProduction.objects.filter(timestamp__date__range=[from_str, to_str])
        
        from collections import defaultdict
        product_summary = defaultdict(lambda: {"product_name": "", "total_quantity": 0})

        monthly_items = []
        for item in items:
            item_data = {
                'push_id': item.push_id,
                'product_id': item.product_id,
                'product_name': item.product_name,
                'quantity_produced': item.quantity_produced,
                'stock_deductions': item.stock_deductions,
                'status': item.status,
                'username': item.username,
                'production_cost_per_unit': item.production_cost_per_unit,
                'total_production_cost': item.total_production_cost,
                'timestamp': item.timestamp.isoformat()
            }
            monthly_items.append(item_data)
            
            product_id = item.product_id
            product_name = item.product_name
            quantity = float(item.quantity_produced)

            product_summary[product_id]["product_name"] = product_name
            product_summary[product_id]["total_quantity"] += quantity

        summary_list = []
        for product_id, data in product_summary.items():
            summary_list.append({
                "product_id": product_id,
                "product_name": data["product_name"],
                "total_quantity": data["total_quantity"]
            })

        result = {
            "summary": summary_list,
            "items": monthly_items
        }

        logger.info(f"User '{username}' retrieved monthly push-to-production records from {from_str} to {to_str}")
        return JsonResponse(result, encoder=DecimalEncoder)

    except Exception as e:
        logger.error(f"Error in get_monthly_push_to_production: {e}")
        return JsonResponse({"error": str(e)}, status=500)