package provider

import (
	"context"
	"fmt"

	"github.com/hashicorp/terraform-plugin-framework/resource"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/planmodifier"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/stringplanmodifier"
	"github.com/hashicorp/terraform-plugin-framework/types"
)

type identityRequest struct {
	Kind      string `json:"kind"`
	Operation string `json:"operation"`
	UserID    string `json:"user_id,omitempty"`
	GroupID   string `json:"group_id,omitempty"`
	Name      string `json:"name,omitempty"`
	UPN       string `json:"upn,omitempty"`
}

type identityResponse struct {
	Found *bool `json:"found"`
	User  *struct {
		ID   string `json:"id"`
		Name string `json:"name"`
		UPN  string `json:"upn"`
	} `json:"user"`
}

func (c *client) invokeIdentity(ctx context.Context, request identityRequest) (identityResponse, error) {
	var response identityResponse
	if request.Kind == "group_membership" && !c.allowedGroups[request.GroupID] {
		return response, fmt.Errorf("group %q is outside the configured group allowlist", request.GroupID)
	}
	if err := c.callSimulator(ctx, request, &response); err != nil {
		return response, err
	}
	if response.Found == nil {
		return response, fmt.Errorf("simulator response is missing found")
	}
	return response, nil
}

type userResource struct{ client *client }

type userModel struct {
	ID   types.String `tfsdk:"id"`
	Name types.String `tfsdk:"name"`
	UPN  types.String `tfsdk:"upn"`
}

var _ resource.Resource = (*userResource)(nil)
var _ resource.ResourceWithConfigure = (*userResource)(nil)

func NewUser() resource.Resource { return &userResource{} }

func (r *userResource) Metadata(_ context.Context, req resource.MetadataRequest, resp *resource.MetadataResponse) {
	resp.TypeName = req.ProviderTypeName + "_user"
}

func (r *userResource) Schema(_ context.Context, _ resource.SchemaRequest, resp *resource.SchemaResponse) {
	replace := []planmodifier.String{stringplanmodifier.RequiresReplace()}
	resp.Schema = schema.Schema{Attributes: map[string]schema.Attribute{
		"id":   schema.StringAttribute{Computed: true, PlanModifiers: []planmodifier.String{stringplanmodifier.UseStateForUnknown()}},
		"name": schema.StringAttribute{Required: true, PlanModifiers: replace},
		"upn":  schema.StringAttribute{Required: true, PlanModifiers: replace},
	}}
}

func (r *userResource) Configure(_ context.Context, req resource.ConfigureRequest, resp *resource.ConfigureResponse) {
	if req.ProviderData == nil {
		return
	}
	c, ok := req.ProviderData.(*client)
	if !ok {
		resp.Diagnostics.AddError("Invalid provider configuration", "The local simulator client was not configured correctly.")
		return
	}
	r.client = c
}

func (r *userResource) Create(ctx context.Context, req resource.CreateRequest, resp *resource.CreateResponse) {
	var data userModel
	resp.Diagnostics.Append(req.Plan.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	result, err := r.client.invokeIdentity(ctx, identityRequest{Kind: "user", Operation: "create", Name: data.Name.ValueString(), UPN: data.UPN.ValueString()})
	if err != nil {
		resp.Diagnostics.AddError("Cannot create user", err.Error())
		return
	}
	if !*result.Found || result.User == nil || result.User.ID == "" ||
		result.User.Name != data.Name.ValueString() || result.User.UPN != data.UPN.ValueString() {
		resp.Diagnostics.AddError("Invalid simulator response", "The created user was not returned as requested.")
		return
	}
	data.ID = types.StringValue(result.User.ID)
	resp.Diagnostics.Append(resp.State.Set(ctx, &data)...)
}

func (r *userResource) Read(ctx context.Context, req resource.ReadRequest, resp *resource.ReadResponse) {
	var data userModel
	resp.Diagnostics.Append(req.State.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	result, err := r.client.invokeIdentity(ctx, identityRequest{Kind: "user", Operation: "read", UserID: data.ID.ValueString()})
	if err != nil {
		resp.Diagnostics.AddError("Cannot read user", err.Error())
		return
	}
	if !*result.Found {
		resp.State.RemoveResource(ctx)
		return
	}
	if result.User == nil || result.User.ID != data.ID.ValueString() || result.User.Name == "" || result.User.UPN == "" {
		resp.Diagnostics.AddError("Invalid simulator response", "The requested user is incomplete or has a different ID.")
		return
	}
	data.Name = types.StringValue(result.User.Name)
	data.UPN = types.StringValue(result.User.UPN)
	resp.Diagnostics.Append(resp.State.Set(ctx, &data)...)
}

func (r *userResource) Update(_ context.Context, _ resource.UpdateRequest, resp *resource.UpdateResponse) {
	resp.Diagnostics.AddError("Unsupported update", "User attributes require replacement.")
}

func (r *userResource) Delete(ctx context.Context, req resource.DeleteRequest, resp *resource.DeleteResponse) {
	var data userModel
	resp.Diagnostics.Append(req.State.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	_, err := r.client.invokeIdentity(ctx, identityRequest{Kind: "user", Operation: "delete", UserID: data.ID.ValueString()})
	if err != nil {
		resp.Diagnostics.AddError("Cannot delete user", err.Error())
	}
}

type groupMembershipResource struct{ client *client }

type groupMembershipModel struct {
	ID      types.String `tfsdk:"id"`
	GroupID types.String `tfsdk:"group_object_id"`
	UserID  types.String `tfsdk:"user_object_id"`
}

var _ resource.Resource = (*groupMembershipResource)(nil)
var _ resource.ResourceWithConfigure = (*groupMembershipResource)(nil)
var _ resource.ResourceWithModifyPlan = (*groupMembershipResource)(nil)

func NewGroupMembership() resource.Resource { return &groupMembershipResource{} }

func (r *groupMembershipResource) Metadata(_ context.Context, req resource.MetadataRequest, resp *resource.MetadataResponse) {
	resp.TypeName = req.ProviderTypeName + "_group_membership"
}

func (r *groupMembershipResource) Schema(_ context.Context, _ resource.SchemaRequest, resp *resource.SchemaResponse) {
	replace := []planmodifier.String{stringplanmodifier.RequiresReplace()}
	resp.Schema = schema.Schema{Attributes: map[string]schema.Attribute{
		"id":              schema.StringAttribute{Computed: true, PlanModifiers: []planmodifier.String{stringplanmodifier.UseStateForUnknown()}},
		"group_object_id": schema.StringAttribute{Required: true, PlanModifiers: replace},
		"user_object_id":  schema.StringAttribute{Required: true, PlanModifiers: replace},
	}}
}

func (r *groupMembershipResource) Configure(_ context.Context, req resource.ConfigureRequest, resp *resource.ConfigureResponse) {
	if req.ProviderData == nil {
		return
	}
	c, ok := req.ProviderData.(*client)
	if !ok {
		resp.Diagnostics.AddError("Invalid provider configuration", "The local simulator client was not configured correctly.")
		return
	}
	r.client = c
}

func (r *groupMembershipResource) ModifyPlan(ctx context.Context, req resource.ModifyPlanRequest, resp *resource.ModifyPlanResponse) {
	if req.Plan.Raw.IsNull() {
		return
	}
	var data groupMembershipModel
	resp.Diagnostics.Append(req.Plan.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	if data.GroupID.IsUnknown() || data.GroupID.IsNull() {
		resp.Diagnostics.AddError("Unknown group target", "The group object ID must be known during planning.")
		return
	}
	if !r.client.allowedGroups[data.GroupID.ValueString()] {
		resp.Diagnostics.AddError("Group not allowed", fmt.Sprintf("Group %q is outside the configured group allowlist.", data.GroupID.ValueString()))
	}
}

func (r *groupMembershipResource) Create(ctx context.Context, req resource.CreateRequest, resp *resource.CreateResponse) {
	var data groupMembershipModel
	resp.Diagnostics.Append(req.Plan.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	result, err := r.client.invokeIdentity(ctx, identityRequest{
		Kind: "group_membership", Operation: "create", GroupID: data.GroupID.ValueString(), UserID: data.UserID.ValueString(),
	})
	if err != nil {
		resp.Diagnostics.AddError("Cannot create group membership", err.Error())
		return
	}
	if !*result.Found {
		resp.Diagnostics.AddError("Invalid simulator response", "The created group membership was not found.")
		return
	}
	data.ID = types.StringValue(data.GroupID.ValueString() + "/" + data.UserID.ValueString())
	resp.Diagnostics.Append(resp.State.Set(ctx, &data)...)
}

func (r *groupMembershipResource) Read(ctx context.Context, req resource.ReadRequest, resp *resource.ReadResponse) {
	var data groupMembershipModel
	resp.Diagnostics.Append(req.State.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	result, err := r.client.invokeIdentity(ctx, identityRequest{
		Kind: "group_membership", Operation: "read", GroupID: data.GroupID.ValueString(), UserID: data.UserID.ValueString(),
	})
	if err != nil {
		resp.Diagnostics.AddError("Cannot read group membership", err.Error())
		return
	}
	if !*result.Found {
		resp.State.RemoveResource(ctx)
		return
	}
	resp.Diagnostics.Append(resp.State.Set(ctx, &data)...)
}

func (r *groupMembershipResource) Update(_ context.Context, _ resource.UpdateRequest, resp *resource.UpdateResponse) {
	resp.Diagnostics.AddError("Unsupported update", "Group membership attributes require replacement.")
}

func (r *groupMembershipResource) Delete(ctx context.Context, req resource.DeleteRequest, resp *resource.DeleteResponse) {
	var data groupMembershipModel
	resp.Diagnostics.Append(req.State.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	_, err := r.client.invokeIdentity(ctx, identityRequest{
		Kind: "group_membership", Operation: "delete", GroupID: data.GroupID.ValueString(), UserID: data.UserID.ValueString(),
	})
	if err != nil {
		resp.Diagnostics.AddError("Cannot delete group membership", err.Error())
	}
}
