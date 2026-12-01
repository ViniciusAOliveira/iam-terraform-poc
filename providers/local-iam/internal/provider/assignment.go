package provider

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os/exec"
	"strings"

	"github.com/hashicorp/terraform-plugin-framework/path"
	"github.com/hashicorp/terraform-plugin-framework/resource"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/planmodifier"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/stringplanmodifier"
	"github.com/hashicorp/terraform-plugin-framework/types"
)

type assignmentResource struct{ client *client }

type assignmentModel struct {
	ID                types.String `tfsdk:"id"`
	ResourceObjectID  types.String `tfsdk:"resource_object_id"`
	AppRoleID         types.String `tfsdk:"app_role_id"`
	PrincipalObjectID types.String `tfsdk:"principal_object_id"`
}

type simulatorRequest struct {
	Operation         string `json:"operation"`
	ResourceObjectID  string `json:"resource_object_id"`
	AssignmentID      string `json:"assignment_id,omitempty"`
	AppRoleID         string `json:"app_role_id,omitempty"`
	PrincipalObjectID string `json:"principal_object_id,omitempty"`
}

type simulatorResponse struct {
	Found      *bool `json:"found"`
	Assignment *struct {
		ID          string `json:"id"`
		AppRoleID   string `json:"appRoleId"`
		PrincipalID string `json:"principalId"`
	} `json:"assignment"`
}

var _ resource.Resource = (*assignmentResource)(nil)
var _ resource.ResourceWithConfigure = (*assignmentResource)(nil)
var _ resource.ResourceWithImportState = (*assignmentResource)(nil)
var _ resource.ResourceWithModifyPlan = (*assignmentResource)(nil)

func NewAssignment() resource.Resource { return &assignmentResource{} }

func (r *assignmentResource) Metadata(_ context.Context, req resource.MetadataRequest, resp *resource.MetadataResponse) {
	resp.TypeName = req.ProviderTypeName + "_app_role_assignment"
}

func (r *assignmentResource) Schema(_ context.Context, _ resource.SchemaRequest, resp *resource.SchemaResponse) {
	replace := []planmodifier.String{stringplanmodifier.RequiresReplace()}
	resp.Schema = schema.Schema{Attributes: map[string]schema.Attribute{
		"id":                  schema.StringAttribute{Computed: true, PlanModifiers: []planmodifier.String{stringplanmodifier.UseStateForUnknown()}},
		"resource_object_id":  schema.StringAttribute{Required: true, PlanModifiers: replace},
		"app_role_id":         schema.StringAttribute{Required: true, PlanModifiers: replace},
		"principal_object_id": schema.StringAttribute{Required: true, PlanModifiers: replace},
	}}
}

func (r *assignmentResource) Configure(_ context.Context, req resource.ConfigureRequest, resp *resource.ConfigureResponse) {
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

func (r *assignmentResource) ModifyPlan(ctx context.Context, req resource.ModifyPlanRequest, resp *resource.ModifyPlanResponse) {
	if req.Plan.Raw.IsNull() {
		return
	}
	var data assignmentModel
	resp.Diagnostics.Append(req.Plan.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	if data.ResourceObjectID.IsUnknown() || data.ResourceObjectID.IsNull() {
		resp.Diagnostics.AddError("Unknown assignment target", "The service-principal object ID must be known during planning.")
		return
	}
	if !r.client.allowed[data.ResourceObjectID.ValueString()] {
		resp.Diagnostics.AddError("Target not allowed", fmt.Sprintf("Service principal %q is outside the configured target allowlist.", data.ResourceObjectID.ValueString()))
	}
}

func (c *client) invoke(ctx context.Context, request simulatorRequest) (simulatorResponse, error) {
	var response simulatorResponse
	if !c.allowed[request.ResourceObjectID] {
		return response, fmt.Errorf("service principal %q is outside the configured target allowlist", request.ResourceObjectID)
	}
	if err := c.callSimulator(ctx, request, &response); err != nil {
		return response, err
	}
	if response.Found == nil {
		return response, fmt.Errorf("simulator response is missing found")
	}
	return response, nil
}

func (c *client) callSimulator(ctx context.Context, request any, response any) error {
	input, err := json.Marshal(request)
	if err != nil {
		return err
	}
	cmd := exec.CommandContext(ctx, "python3", c.simulatorPath)
	cmd.Stdin = bytes.NewReader(input)
	var stdout, stderr bytes.Buffer
	cmd.Stdout, cmd.Stderr = &stdout, &stderr
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("simulator operation failed: %w: %s", err, strings.TrimSpace(stderr.String()))
	}
	if err := json.Unmarshal(stdout.Bytes(), response); err != nil {
		return fmt.Errorf("invalid simulator response: %w", err)
	}
	return nil
}

func splitID(id string) (string, string, error) {
	parts := strings.Split(id, "/")
	if len(parts) != 2 || parts[0] == "" || parts[1] == "" {
		return "", "", fmt.Errorf("assignment ID must be <service-principal-object-id>/<assignment-id>")
	}
	return parts[0], parts[1], nil
}

func (r *assignmentResource) Create(ctx context.Context, req resource.CreateRequest, resp *resource.CreateResponse) {
	var data assignmentModel
	resp.Diagnostics.Append(req.Plan.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	result, err := r.client.invoke(ctx, simulatorRequest{
		Operation: "create", ResourceObjectID: data.ResourceObjectID.ValueString(),
		AppRoleID: data.AppRoleID.ValueString(), PrincipalObjectID: data.PrincipalObjectID.ValueString(),
	})
	if err != nil {
		resp.Diagnostics.AddError("Cannot create assignment", err.Error())
		return
	}
	if !*result.Found || result.Assignment == nil || result.Assignment.ID == "" ||
		result.Assignment.AppRoleID != data.AppRoleID.ValueString() ||
		result.Assignment.PrincipalID != data.PrincipalObjectID.ValueString() {
		resp.Diagnostics.AddError("Invalid simulator response", "The created assignment was not returned as requested.")
		return
	}
	data.ID = types.StringValue(data.ResourceObjectID.ValueString() + "/" + result.Assignment.ID)
	resp.Diagnostics.Append(resp.State.Set(ctx, &data)...)
}

func (r *assignmentResource) Read(ctx context.Context, req resource.ReadRequest, resp *resource.ReadResponse) {
	var data assignmentModel
	resp.Diagnostics.Append(req.State.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	target, assignmentID, err := splitID(data.ID.ValueString())
	if err != nil {
		resp.Diagnostics.AddError("Invalid assignment ID", err.Error())
		return
	}
	result, err := r.client.invoke(ctx, simulatorRequest{Operation: "read", ResourceObjectID: target, AssignmentID: assignmentID})
	if err != nil {
		resp.Diagnostics.AddError("Cannot read assignment", err.Error())
		return
	}
	if !*result.Found {
		resp.State.RemoveResource(ctx)
		return
	}
	if result.Assignment == nil || result.Assignment.ID != assignmentID ||
		result.Assignment.AppRoleID == "" || result.Assignment.PrincipalID == "" {
		resp.Diagnostics.AddError("Invalid simulator response", "The requested assignment is incomplete or has a different ID.")
		return
	}
	data.ResourceObjectID = types.StringValue(target)
	data.AppRoleID = types.StringValue(result.Assignment.AppRoleID)
	data.PrincipalObjectID = types.StringValue(result.Assignment.PrincipalID)
	resp.Diagnostics.Append(resp.State.Set(ctx, &data)...)
}

func (r *assignmentResource) Update(_ context.Context, _ resource.UpdateRequest, resp *resource.UpdateResponse) {
	resp.Diagnostics.AddError("Unsupported update", "Assignment attributes require replacement.")
}

func (r *assignmentResource) Delete(ctx context.Context, req resource.DeleteRequest, resp *resource.DeleteResponse) {
	var data assignmentModel
	resp.Diagnostics.Append(req.State.Get(ctx, &data)...)
	if resp.Diagnostics.HasError() {
		return
	}
	target, assignmentID, err := splitID(data.ID.ValueString())
	if err == nil {
		_, err = r.client.invoke(ctx, simulatorRequest{Operation: "delete", ResourceObjectID: target, AssignmentID: assignmentID})
	}
	if err != nil {
		resp.Diagnostics.AddError("Cannot delete assignment", err.Error())
	}
}

func (r *assignmentResource) ImportState(ctx context.Context, req resource.ImportStateRequest, resp *resource.ImportStateResponse) {
	target, _, err := splitID(req.ID)
	if err != nil {
		resp.Diagnostics.AddError("Invalid assignment ID", err.Error())
		return
	}
	if !r.client.allowed[target] {
		resp.Diagnostics.AddError("Target not allowed", fmt.Sprintf("Service principal %q is outside the configured target allowlist.", target))
		return
	}
	resp.Diagnostics.Append(resp.State.SetAttribute(ctx, path.Root("id"), req.ID)...)
}
